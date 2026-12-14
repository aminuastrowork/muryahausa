from enum import StrEnum


class Dialect(StrEnum):
    KANO = "kano"
    SOKOTO = "sokoto"
    ZARIA = "zaria"
    BAUCHI = "bauchi"
    ENGAUSA = "engausa"


class Domain(StrEnum):
    GENERAL = "general"
    FINTECH = "fintech"
    AGRI = "agri"
    HEALTH = "health"


class ConsentTier(StrEnum):
    OPEN_CC = "open_cc"
    RESEARCH_ONLY = "research_only"
    COMMERCIAL_PARTNER = "commercial_partner"


class AgeGroup(StrEnum):
    AGE_18_24 = "18-24"
    AGE_25_34 = "25-34"
    AGE_35_44 = "35-44"
    AGE_45_PLUS = "45+"


class ClipStatus(StrEnum):
    PENDING_UPLOAD = "pending_upload"
    PENDING_VALIDATION = "pending_validation"
    VALIDATED = "validated"
    REJECTED = "rejected"


class VoteDecision(StrEnum):
    APPROVE = "approve"
    REJECT = "reject"
