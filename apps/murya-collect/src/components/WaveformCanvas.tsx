"use client";

import { useEffect, useRef } from "react";

interface WaveformCanvasProps {
  stream: MediaStream | null;
  isRecording: boolean;
}

export function WaveformCanvas({ stream, isRecording }: WaveformCanvasProps) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const drawIdle = () => {
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      const midY = canvas.height / 2;
      const grad = ctx.createLinearGradient(0, 0, canvas.width, 0);
      grad.addColorStop(0, "rgba(139, 92, 246, 0.25)");
      grad.addColorStop(0.5, "rgba(34, 211, 238, 0.55)");
      grad.addColorStop(1, "rgba(16, 185, 129, 0.25)");
      ctx.fillStyle = grad;
      ctx.fillRect(12, midY - 1, canvas.width - 24, 2);
    };

    if (!stream || !isRecording) {
      drawIdle();
      return;
    }

    const AudioCtx =
      window.AudioContext ||
      (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
    const audioCtx = new AudioCtx();
    const source = audioCtx.createMediaStreamSource(stream);
    const analyser = audioCtx.createAnalyser();
    analyser.fftSize = 64;
    source.connect(analyser);

    const bufferLength = analyser.frequencyBinCount;
    const dataArray = new Uint8Array(bufferLength);
    let rafId = 0;

    const render = () => {
      analyser.getByteFrequencyData(dataArray);
      ctx.clearRect(0, 0, canvas.width, canvas.height);

      const barCount = 28;
      const gap = 4;
      const barWidth = (canvas.width - 16 - gap * (barCount - 1)) / barCount;

      for (let i = 0; i < barCount; i += 1) {
        const value = dataArray[i % bufferLength] ?? 0;
        const barHeight = Math.max(6, (value / 255) * (canvas.height - 12));
        const x = 8 + i * (barWidth + gap);
        const y = (canvas.height - barHeight) / 2;

        const barGrad = ctx.createLinearGradient(x, y, x, y + barHeight);
        barGrad.addColorStop(0, "#22d3ee");
        barGrad.addColorStop(0.5, "#10b981");
        barGrad.addColorStop(1, "#a78bfa");
        ctx.fillStyle = barGrad;
        ctx.fillRect(x, y, barWidth, barHeight);
      }

      rafId = window.requestAnimationFrame(render);
    };

    rafId = window.requestAnimationFrame(render);

    return () => {
      window.cancelAnimationFrame(rafId);
      source.disconnect();
      audioCtx.close().catch(() => undefined);
    };
  }, [stream, isRecording]);

  return (
    <canvas
      ref={canvasRef}
      width={340}
      height={76}
      aria-label="Live microphone cosmic waveform"
      className="h-[76px] w-full rounded-2xl border border-indigo-400/20 bg-[#070b1a]/90 shadow-inner"
    />
  );
}
