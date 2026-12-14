import asyncio

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import create_engine_and_sessionmaker
from app.models import Dialect, Domain, Prompt

SEED_PROMPTS: list[tuple[str, Dialect, Domain]] = [
    # General (8)
    ("Ina kwana, ya aiki da gajiyar hanya?", Dialect.KANO, Domain.GENERAL),
    ("Za mu hadu a kasuwa bayan sallar Azahar.", Dialect.KANO, Domain.GENERAL),
    ("Yau garin ya yi sanyi sosai da safe.", Dialect.SOKOTO, Domain.GENERAL),
    ("Don Allah ka turo mini sakon idan ka iso gida.", Dialect.ZARIA, Domain.GENERAL),
    ("Mun gode da ziyarar da kuka kawo mana a Bauchi.", Dialect.BAUCHI, Domain.GENERAL),
    ("Ka kira ni on WhatsApp idan network din ya dawo.", Dialect.ENGAUSA, Domain.GENERAL),
    ("Ina so in koyi yadda ake rubuta Hausa daidai.", Dialect.ZARIA, Domain.GENERAL),
    ("Akwai cunkoson ababen hawa a hanyar Sabon Gari yau.", Dialect.KANO, Domain.GENERAL),
    # Fintech (8)
    ("Ina son in tura kudi zuwa asusun abokina ta waya.", Dialect.KANO, Domain.FINTECH),
    ("Nawa ne kudin cire dubu goma a wurin mai POS?", Dialect.ENGAUSA, Domain.FINTECH),
    ("Ka duba balance dinka kafin ka yi transfer din.", Dialect.ENGAUSA, Domain.FINTECH),
    ("Kada ka ba kowa lambar sirri ta katin bankinka.", Dialect.KANO, Domain.FINTECH),
    ("Sakon alert bai shigo ba har yanzu bayan an tura kudin.", Dialect.ENGAUSA, Domain.FINTECH),
    ("Ina bukatar bude karamin asusun ajiya don kasuwancina.", Dialect.SOKOTO, Domain.FINTECH),
    ("Aikin biyan kudin wuta da ruwa ta manhaja yana da sauki.", Dialect.ZARIA, Domain.FINTECH),
    ("Zan sayi katin waya da data na naira dari biyar.", Dialect.ENGAUSA, Domain.FINTECH),
    # Agriculture (7)
    ("Damina ta fara sauka, manoma sun fara shirin shuka.", Dialect.BAUCHI, Domain.AGRI),
    ("Nawa ake sayar da buhun masara da gero a kasuwar yau?", Dialect.KANO, Domain.AGRI),
    ("Muna bukatar taki mai kyau don amfanin gona ya yi albarka.", Dialect.SOKOTO, Domain.AGRI),
    ("Kiwo na shanu da tumaki yana bukatar ruwa mai tsafta.", Dialect.BAUCHI, Domain.AGRI),
    ("Zafi ya yi yawa, ya kamata a yi ban ruwa da yamma.", Dialect.ZARIA, Domain.AGRI),
    ("Manoman gyada sun samu riba sosai a wannan kakar.", Dialect.KANO, Domain.AGRI),
    ("Ka duba weather forecast kafin ka fesa maganin kwari a gona.", Dialect.ENGAUSA, Domain.AGRI),
    # Health (7)
    ("Yana da muhimmanci a kwana cikin gidan sauro don kariya daga zazzabi.", Dialect.KANO, Domain.HEALTH),
    ("Ki kai yaro asibiti don a yi masa allurar rigakafi.", Dialect.SOKOTO, Domain.HEALTH),
    ("Shan ruwa mai tsafta yana hana cututtukan ciki.", Dialect.BAUCHI, Domain.HEALTH),
    ("Likita ya ce in sha wannan maganin sau biyu a rana.", Dialect.ZARIA, Domain.HEALTH),
    ("Idan zazzabi ya ki sauka bayan kwana biyu, a je clinic da gaggawa.", Dialect.ENGAUSA, Domain.HEALTH),
    ("Wanke hannu da sabulu kafin cin abinci yana kare lafiya.", Dialect.KANO, Domain.HEALTH),
    ("Mata masu juna biyu su rika zuwa awo a asibiti akai-akai.", Dialect.ZARIA, Domain.HEALTH),
]


async def seed_prompts(session: AsyncSession) -> int:
    """Insert initial Hausa and Engausa prompts idempotently. Returns number inserted."""
    existing_texts = set((await session.scalars(select(Prompt.text))).all())
    inserted = 0
    for text, dialect, domain in SEED_PROMPTS:
        if text not in existing_texts:
            session.add(Prompt(text=text, dialect=dialect, domain=domain, is_active=True))
            existing_texts.add(text)
            inserted += 1
    if inserted > 0:
        await session.commit()
    return inserted


async def _run_cli() -> None:
    engine, session_factory = create_engine_and_sessionmaker()
    try:
        async with session_factory() as session:
            count = await seed_prompts(session)
            print(f"Seeded {count} prompts (total catalog size: {len(SEED_PROMPTS)}).")
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(_run_cli())
