"""CLI for burner SDK + service workflows."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional, cast

import typer

from burner.adapters import get_autogen_function_map, get_autogen_tool_specs, get_crewai_tools
from burner.config import get_settings
from burner.models import IdentityRequest, IdentitySecrets
from burner.providers.email import MailTmProvider, StubEmailProvider
from burner.sdk.client import BurnerClient

app = typer.Typer(help="burnd: SDK + CLI prototype for disposable identities")
framework_app = typer.Typer(help="Framework adapter helper commands")
app.add_typer(framework_app, name="frameworks")


def _write_json(path: Path, payload: object) -> None:
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=True), encoding="utf-8")


def _load_json(path: Path) -> dict[str, object]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise typer.BadParameter(f"expected JSON object in {path}")
    return cast(dict[str, object], payload)


@app.command()
def create(
    task: str = typer.Option(..., "--task", help="Task description for persona seeding"),
    output: Path = typer.Option(Path("identity.json"), "--output", "-o", help="Public identity output"),
    secrets_output: Optional[Path] = typer.Option(
        None,
        "--secrets-output",
        help="Optional path for secrets payload (never written by default)",
    ),
    region: str = typer.Option("US", "--region"),
    provider: str = typer.Option("mailtm", "--provider"),
    purpose: Optional[str] = typer.Option(None, "--purpose"),
    target_domain: Optional[str] = typer.Option(None, "--target-domain"),
    tags: list[str] = typer.Option([], "--tag"),
    ttl_seconds: int = typer.Option(3600, "--ttl-seconds"),
    include_email: bool = typer.Option(True, "--include-email/--no-email"),
    include_browser_profile: bool = typer.Option(
        True, "--include-browser-profile/--no-browser-profile"
    ),
    include_secrets: bool = typer.Option(False, "--include-secrets/--no-secrets"),
) -> None:
    typer.secho("Creating burnd identity...", fg=typer.colors.GREEN)

    request = IdentityRequest(
        task=task,
        region=region,
        provider=provider,
        purpose=purpose,
        target_domain=target_domain,
        tags=tags,
        ttl_seconds=ttl_seconds,
        include_email=include_email,
        include_browser_profile=include_browser_profile,
    )

    client = BurnerClient()
    bundle = client.create_identity(request, include_secrets=include_secrets or secrets_output is not None)

    if include_secrets and secrets_output is None:
        _write_json(output, bundle.model_dump(mode="json"))
    else:
        _write_json(output, bundle.public.model_dump(mode="json"))

    if secrets_output and bundle.secrets:
        _write_json(secrets_output, bundle.secrets.model_dump(mode="json"))

    snippet = output.with_name("use_this.py")
    snippet.write_text(
        (
            "# burnd SDK quick start\n"
            "from burner.models import IdentityRequest\n"
            "from burner.sdk import create_identity\n\n"
            f"request = IdentityRequest(task={task!r})\n"
            "bundle = create_identity(request)\n"
            "print(bundle.public.email.address if bundle.public.email else 'no email')\n"
        ),
        encoding="utf-8",
    )

    typer.secho(f"Saved public identity to {output}", fg=typer.colors.GREEN)
    if secrets_output and bundle.secrets:
        typer.secho(f"Saved secrets to {secrets_output}", fg=typer.colors.YELLOW)


@app.command()
def get(
    identity_id: str = typer.Argument(..., help="Identity UUID"),
    include_secrets: bool = typer.Option(False, "--include-secrets/--no-secrets"),
) -> None:
    client = BurnerClient()
    bundle = client.get_identity(identity_id, include_secrets=include_secrets)
    typer.echo(json.dumps(bundle.model_dump(mode="json"), indent=2, ensure_ascii=True))


@app.command()
def poll(
    identity_id: str = typer.Option("", "--identity-id"),
    identity_file: Optional[Path] = typer.Option(None, "--identity-file"),
    secrets_file: Optional[Path] = typer.Option(None, "--secrets-file"),
    limit: int = typer.Option(20, "--limit"),
) -> None:
    if identity_id:
        messages = BurnerClient().poll_inbox(identity_id, limit=limit)
        typer.echo(json.dumps([m.model_dump(mode="json") for m in messages], indent=2, ensure_ascii=True))
        return

    if not identity_file or not secrets_file:
        raise typer.BadParameter("provide --identity-id OR both --identity-file and --secrets-file")

    identity_payload = _load_json(identity_file)
    secrets_payload = _load_json(secrets_file)
    secrets = IdentitySecrets.model_validate(secrets_payload)
    provider_name_obj = identity_payload.get("provider")
    if provider_name_obj is None:
        public_payload = identity_payload.get("public")
        if isinstance(public_payload, dict):
            provider_name_obj = public_payload.get("provider")
    provider_name = provider_name_obj if isinstance(provider_name_obj, str) else "mailtm"

    provider = MailTmProvider() if provider_name == "mailtm" else StubEmailProvider()
    if secrets.email is None:
        raise typer.BadParameter("secrets file does not include email secrets")

    messages = provider.poll_messages(secrets.email, limit=limit)
    typer.echo(json.dumps([m.model_dump(mode="json") for m in messages], indent=2, ensure_ascii=True))


@app.command()
def rotate(
    identity_id: str = typer.Argument(..., help="Identity UUID"),
    reason: Optional[str] = typer.Option(None, "--reason"),
    include_secrets: bool = typer.Option(False, "--include-secrets/--no-secrets"),
) -> None:
    bundle = BurnerClient().rotate_identity(identity_id, reason=reason, include_secrets=include_secrets)
    typer.echo(json.dumps(bundle.model_dump(mode="json"), indent=2, ensure_ascii=True))


@app.command()
def dispose(identity_id: str = typer.Argument(..., help="Identity UUID")) -> None:
    BurnerClient().dispose_identity(identity_id)
    typer.secho(f"Disposed identity {identity_id}", fg=typer.colors.GREEN)


@app.command()
def status() -> None:
    settings = get_settings()
    payload = {
        "guardrail_mode": settings.guardrail_mode,
        "default_provider": settings.default_provider,
        "provider_fallback_order": settings.provider_fallback_order,
        "max_identity_ttl_seconds": settings.max_identity_ttl_seconds,
        "max_rotations_per_hour": settings.max_rotations_per_hour,
    }
    typer.echo(json.dumps(payload, indent=2, ensure_ascii=True))


@framework_app.command("langchain")
def langchain_tools() -> None:
    try:
        from burner.adapters import get_langchain_tools

        tools = get_langchain_tools()
        typer.echo(f"Loaded {len(tools)} LangChain tools")
    except Exception as exc:
        typer.secho(str(exc), fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc


@framework_app.command("crewai")
def crewai_tools() -> None:
    tools = get_crewai_tools()
    typer.echo(json.dumps([{"name": t.name, "description": t.description} for t in tools], indent=2))


@framework_app.command("autogen")
def autogen_specs() -> None:
    payload = {
        "tool_specs": get_autogen_tool_specs(),
        "functions": sorted(get_autogen_function_map().keys()),
    }
    typer.echo(json.dumps(payload, indent=2))


if __name__ == "__main__":
    app()
