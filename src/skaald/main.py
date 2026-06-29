"""CLI entrypoint and business logic for Skaald."""

import asyncio
import os
import sys
from datetime import UTC, datetime
from pathlib import Path

import cyclopts
import uvicorn
from obsidian_cli_wrapper import ObsidianClient
from pydantic_ai import Agent, Tool
from pydantic_ai.common_tools.duckduckgo import duckduckgo_search_tool
from pydantic_ai.common_tools.web_fetch import web_fetch_tool
from pydantic_ai_skills import SkillsCapability
from qdrant_client import QdrantClient
from yaml import safe_load

from skaald import __version__
from skaald.configs import CampaignConfigs
from skaald.models import AgentConfig
from skaald.tools.obsidian import obsidian_toolset
from skaald.tools.rag import retrieve_context

app = cyclopts.App(
    name="skaald",
    version=f"Skaald version {__version__}",
    config=cyclopts.config.Yaml(path="campaign.yaml"),
)


def load_prompt_with_campaign(
    system_prompt_path: Path,
    campaign_config: CampaignConfigs,
) -> str:
    """Load prompt template and inject campaign context.

    Args:
        system_prompt_path: Path to system_prompt.md file
        campaign_config: CampaignConfigs instance

    Returns:
        Rendered prompt with campaign details

    """
    prompt_template = system_prompt_path.read_text()

    # Inject campaign context into prompt
    return prompt_template.format(
        campaign_name=campaign_config.campaign_name,
        campaign_id=campaign_config.campaign_id,
        setting=campaign_config.setting,
        tone=campaign_config.tone,
        game_system=campaign_config.game_system,
        party_name=campaign_config.party_name,
        date=datetime.now(tz=UTC).strftime("%Y-%m-%d"),
    )


def get_vault_path(client: ObsidianClient) -> Path:
    """Return the full file path of the obsidian vault."""
    vault_path: Path | None = None
    vault_info = client.vault_info()
    for info in vault_info.splitlines():
        key, value = info.split("\t")
        if key == "path":
            vault_path = Path(value)
            break
    if vault_path is None:
        msg = "vault does not exits."
        raise FileNotFoundError(msg)
    if not vault_path.exists():
        msg = "vault path does not exists"
        raise FileNotFoundError(msg)
    return vault_path


@app.default
def web_ui(
    config: Path,
    host: str = "0.0.0.0",  # noqa: S104
    port: int = 8081,
    model: str = "ollama:gemma4:e4b",
) -> None:
    """Start the Session Recorder agent.

    Args:
        config: File path to a Campaign config
        model: LLM model to use (ollama or claude)
        host: Host to bind uvicorn server
        port: Port to bind uvicorn server

    """
    campaign = CampaignConfigs.model_validate(
        safe_load(config.read_text()),
    )
    obsidian_client = ObsidianClient(vault=campaign.obsidian_vault)
    vector_db_client = QdrantClient(
        os.environ.get("QDRANT_BASE_URL", "http://localhost:6333"),
    )
    agent = Agent(
        model=model,
        system_prompt=(
            load_prompt_with_campaign(
                Path(__file__).parent / "system_prompt.md",
                campaign,
            )
        ),
        deps_type=AgentConfig,
        capabilities=[
            SkillsCapability(
                directories=[
                    Path().home() / ".agents/skills",
                    get_vault_path(obsidian_client) / "z_Skaald/skills",
                ],
            ),
        ],
        tools=[
            duckduckgo_search_tool(),
            web_fetch_tool(),
            Tool(retrieve_context, takes_ctx=True),
        ],
        toolsets=[obsidian_toolset],
    )

    sys.stdout.write(
        f"Starting Session Recorder agent for campaign: {campaign.campaign_name}\n",
    )
    cfg = uvicorn.Config(
        agent.to_web(
            deps=AgentConfig(
                obsidian_client=obsidian_client,
                vectordb_client=vector_db_client,
                campaign_config=campaign,
            ),
        ),
        host=host,
        port=port,
    )

    server = uvicorn.Server(cfg)
    asyncio.run(server.serve())
