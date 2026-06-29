"""Pydantic models for Skaald runtime configs."""

import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal
from uuid import uuid4

import yaml
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from slugify import slugify


class CampaignConfigs(BaseSettings):
    """Campaign configuration loaded from campaigns/{slug}/config.yaml."""

    # Metadata
    campaign_id: str = Field(
        description="Unique identifier for the campaign (UUID or slug format).",
        examples=["dragon-slayers", "7c8d9e0f-1a2b-3c4d-5e6f-7g8h9i0j1k2l"],
    )
    campaign_name: str = Field(
        description="Display name of the campaign.",
        examples=["The Domain of Austerus", "Castle Ravenloft"],
    )
    created_date: datetime = Field(
        description="Timestamp when the campaign was created.",
        examples=["2024-01-15T10:30:00"],
    )
    party_name: str = Field(
        description="Name of the player character party or adventuring group.",
        examples=["The A-Men", "Dragon Slayers", "Fellowship of the Ninth"],
    )
    status: Literal["active", "paused", "completed", "archived"] = Field(
        description="Current status of the campaign.",
        examples=["active"],
    )

    # Narrative Setup
    setting: str = Field(
        description="The world setting this campaign takes place in.",
        examples=["Forgotten Realms", "Grey Hawk", "Blackmoor"],
    )
    tone: str = Field(
        description="The feel of the overall campaign",
        examples=["Swords and Sorcery", "High Fantasy"],
    )

    # System Configuration
    game_system: str = Field(
        description="The tabletop RPG system being used.",
        examples=["D&D", "Pathfinder", "OSE", "BECMI"],
    )
    edition: str = Field(
        description="Edition or version of the game system.",
        examples=["5e", "1e", "Classic", "2nd Edition"],
    )
    active_supplements: list[str] = Field(
        default=[],
        description="List of supplement books or modules active in this campaign.",
        examples=[["Xanathar's Guide to Everything", "Tasha's Cauldron of Everything"]],
    )
    house_rules: list[str] = Field(
        default=[],
        description="Custom house rules or modifications to the base system.",
        examples=[["Exploding Dice", "Shields will be splintered"]],
    )

    # Time Tracking
    campaign_start_date: datetime = Field(
        description="In-world date when the campaign began.",
        examples=["2024-03-20T00:00:00"],
    )
    current_ingame_date_year: int = Field(
        description="Current in-game year.",
        examples=[1492],
    )
    current_ingame_date_month: int = Field(
        description="Current in-game month (1-12).",
        ge=1,
        le=12,
        examples=[6],
    )
    current_ingame_date_day: int = Field(
        description="Current in-game day (1-31, depends on calendar system).",
        ge=1,
        le=31,
        examples=[15],
    )
    time_scale: str = Field(
        default="one_to_one",
        description="The time scale in which to manage gameplay and narrative flow.",
        examples=["one_to_one", "variable"],
    )

    # External knowledge bases
    obsidian_vault: str = Field(
        description="Obsidian vault name used by Obsidian CLI to identify the vault.",
        default="TTRPG",
    )

    model_config = SettingsConfigDict(arbitrary_types_allowed=True)


def new_campaign() -> CampaignConfigs:
    """Generate a new campaign configuration."""
    sys.stdout.write(
        "Welcome to Skaald! "
        "To get started, please fill out the campaign questionaire below.\n\n",
    )

    name = input("What would you like to call your new campaign: ")
    party = input("What is the party/company name: ")
    setting = input("What is the setting (leave empty if initially unknown): ")
    tone = input("What is the tone of the over archingg campaign: ")

    campaign = CampaignConfigs(
        campaign_id=str(uuid4()),
        campaign_name=name,
        party_name=party,
        created_date=datetime.now(tz=UTC),
        tone=tone,
        setting=setting,
        status="active",
        game_system="Old School Essentials",
        edition="Classic Fantasy",
        active_supplements=[
            "Carcass Crawler",
            "On Downtime and Demsnes",
        ],
        house_rules=[
            "Exploding dice",
            "Critical failures on 1d20 roll",
            "Spell criticals on nat 20",
        ],
        campaign_start_date=datetime.now(tz=UTC),
        current_ingame_date_year=100,
        current_ingame_date_month=11,
        current_ingame_date_day=29,
        time_scale="one_to_one",
        obsidian_vault="TTRPG",
    )
    output = Path(f"campaigns/{slugify(name)}/config.yaml")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.touch(mode=0o666)
    with output.open("w") as fp:
        yaml.dump(campaign.model_dump(), fp)

    return campaign
