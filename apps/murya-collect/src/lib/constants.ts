import type { AgeGroup, ConsentTier, Dialect, Domain } from "@/types/murya";

export const DIALECT_OPTIONS: { value: Dialect; label: string; region: string }[] = [
  { value: "kano", label: "Kano", region: "Kano / Standard" },
  { value: "sokoto", label: "Sokoto", region: "Sakkwatanci" },
  { value: "zaria", label: "Zaria", region: "Zazzaganci" },
  { value: "bauchi", label: "Bauchi", region: "Bauchi" },
  { value: "engausa", label: "Engausa", region: "Hausa-English code-switching" },
];

export const DOMAIN_OPTIONS: { value: Domain; label: string }[] = [
  { value: "general", label: "General" },
  { value: "fintech", label: "Fintech" },
  { value: "agri", label: "Agriculture" },
  { value: "health", label: "Health" },
];

export const AGE_GROUP_OPTIONS: AgeGroup[] = ["18-24", "25-34", "35-44", "45+"];

export const CONSENT_TIERS: {
  value: ConsentTier;
  label: string;
  description: string;
}[] = [
  {
    value: "open_cc",
    label: "Open Community (CC BY-NC-SA 4.0)",
    description: "Share openly for non-commercial Hausa AI & academic research.",
  },
  {
    value: "research_only",
    label: "Research Only",
    description: "Restrict usage strictly to non-commercial academic research.",
  },
  {
    value: "commercial_partner",
    label: "Open + Commercial Sustainability",
    description: "Allow Enovate Lab commercial API licensing to fund community rewards.",
  },
];
