import { loadAuthSession, uploadClipFlow } from "@/lib/api";
import type { QueuedRecording } from "@/types/murya";

const DB_NAME = "murya-collect-offline";
const DB_VERSION = 1;
const STORE_NAME = "queued_clips";

function openDb(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    const req = indexedDB.open(DB_NAME, DB_VERSION);
    req.onupgradeneeded = () => {
      const db = req.result;
      if (!db.objectStoreNames.contains(STORE_NAME)) {
        db.createObjectStore(STORE_NAME, { keyPath: "id" });
      }
    };
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });
}

export async function enqueueRecording(item: QueuedRecording): Promise<void> {
  const db = await openDb();
  try {
    await new Promise<void>((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, "readwrite");
      tx.objectStore(STORE_NAME).put(item);
      tx.oncomplete = () => resolve();
      tx.onerror = () => reject(tx.error);
    });
  } finally {
    db.close();
  }
}

export async function listQueuedRecordings(): Promise<QueuedRecording[]> {
  if (typeof indexedDB === "undefined") return [];
  const db = await openDb();
  try {
    return await new Promise<QueuedRecording[]>((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, "readonly");
      const req = tx.objectStore(STORE_NAME).getAll();
      req.onsuccess = () => {
        const items = (req.result as QueuedRecording[]) || [];
        items.sort((a, b) => a.created_at - b.created_at);
        resolve(items);
      };
      req.onerror = () => reject(req.error);
    });
  } finally {
    db.close();
  }
}

export async function removeQueuedRecording(id: string): Promise<void> {
  const db = await openDb();
  try {
    await new Promise<void>((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, "readwrite");
      tx.objectStore(STORE_NAME).delete(id);
      tx.oncomplete = () => resolve();
      tx.onerror = () => reject(tx.error);
    });
  } finally {
    db.close();
  }
}

export async function countQueuedRecordings(): Promise<number> {
  const items = await listQueuedRecordings();
  return items.length;
}

export async function syncQueuedRecordings(): Promise<{ synced: number; remaining: number }> {
  const session = loadAuthSession();
  const items = await listQueuedRecordings();
  if (!session?.access_token) {
    return { synced: 0, remaining: items.length };
  }

  let synced = 0;
  for (const item of items) {
    try {
      await uploadClipFlow({
        promptId: item.prompt_id,
        dialect: item.dialect,
        consentTier: item.consent_tier,
        contentType: item.content_type,
        durationSec: item.duration_sec,
        blob: item.blob,
      });
      await removeQueuedRecording(item.id);
      synced += 1;
    } catch {
      break;
    }
  }

  const remaining = await countQueuedRecordings();
  return { synced, remaining };
}
