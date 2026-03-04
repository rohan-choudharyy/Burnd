"""Persona generation helpers."""

from __future__ import annotations

import hashlib

from faker import Faker
from slugify import slugify

from burner.models import PersonaProfile


_REGION_TO_LOCALE = {
    "US": "en_US",
    "IN": "en_IN",
    "UK": "en_GB",
    "CA": "en_CA",
    "AU": "en_AU",
}


def _seed_for(task: str, collision_index: int) -> int:
    source = f"{task}:{collision_index}".encode("utf-8")
    return int(hashlib.md5(source).hexdigest(), 16) % (2**32)


def generate_persona_profile(task: str, region: str = "US", collision_index: int = 0) -> PersonaProfile:
    seed = _seed_for(task, collision_index)
    Faker.seed(seed)
    locale = _REGION_TO_LOCALE.get(region.upper(), "en_US")
    fake = Faker(locale)

    first = fake.first_name()
    last = fake.last_name()
    username = slugify(f"{first}{last}")[:20].lower()

    return PersonaProfile(
        full_name=f"{first} {last}",
        first_name=first,
        last_name=last,
        username=username,
        address=fake.address().replace("\n", ", "),
        bio=fake.sentence(nb_words=12),
        avatar_url=f"https://i.pravatar.cc/150?u={username}",
        birthdate=str(fake.date_of_birth(minimum_age=22, maximum_age=45)),
        seed=seed,
    )


def generate_persona(task: str = "") -> dict[str, object]:
    """Backward-compatible dict response for legacy imports."""
    return generate_persona_profile(task=task, region="US", collision_index=0).model_dump(mode="json")
