"""Versioned Spanish electricity-dispute packets from local records."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from . import core

OFFICIAL_REFERENCES = [
    {
        "label": "BOE — Real Decreto 1955/2000, electricity supply procedures",
        "url": "https://www.boe.es/buscar/act.php?id=BOE-A-2000-24019",
    },
    {
        "label": "CNMC — energy claims and consumer information",
        "url": "https://www.cnmc.es/sectores-que-regulamos/energia",
    },
    {
        "label": "Spain — how to file a consumer complaint",
        "url": "https://www.dsca.gob.es/es/consumo/como-reclamar-conflicto-consumo",
    },
    {
        "label": "Spain — online consumer complaints portal",
        "url": "https://portal-ccu.consumo.gob.es/",
    },
]
PACKET_KEYS = {
    "provider",
    "distributor",
    "cups",
    "service_address",
    "account_holder",
    "bill_id",
    "issue_summary",
    "facts",
    "observations",
    "requested_actions",
    "disputed_amount",
    "currency",
    "inspection_charge_quote",
    "reply_deadline",
}
EVIDENCE_REQUESTS = [
    "La factura completa y el desglose de todos los cargos del periodo reclamado.",
    "La curva de consumo cuarto-horaria o horaria atribuida al CUPS.",
    "El número de contador, las lecturas actual y anterior, el tipo de lectura y sus fechas.",
    "Los registros de máxima potencia y de actuación del ICP o protecciones.",
    "Cualquier informe de inspección del punto de suministro, quién la ordenó y qué encontró.",
    "La explicación escrita de la distribuidora sobre el consumo registrado mientras el titular observó los plomos desconectados.",
    "La base contractual o normativa de cualquier cargo por inspección o gestión.",
]
DEFAULT_ACTIONS = [
    "Registrad este mensaje como una reclamación formal por continuidad del suministro y posible error de medida.",
    "Solicitad a la distribuidora una inspección del punto de suministro y comunicadme por escrito la cita.",
    "No cobréis ninguna inspección o gestión sin facilitar antes un presupuesto desglosado y su base legal o contractual.",
    "Corregid cualquier consumo o línea de factura incorrectos y confirmad el resultado por escrito.",
    "Explicad cómo puedo impugnar el resultado si la distribuidora no encuentra ningún fallo.",
    "Ofreced un plan de pago para cualquier importe reclamado mientras se investiga.",
]


class DisputeError(core.FinanceError):
    """A dispute packet that cannot be prepared safely."""


def _text(value: object, label: str, limit: int = 1_000) -> str:
    return core._clean_text(value, label, limit)


def _list_text(
    value: object, label: str, *, maximum: int, limit: int = 1_000
) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, list):
        raise DisputeError(f"{label} must be a list")
    if len(value) > maximum:
        raise DisputeError(f"{label} has too many entries")
    rows = [_text(item, f"{label} entry", limit) for item in value]
    return [row for row in rows if row]


def _datetime(value: object, label: str) -> str:
    try:
        parsed = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
    except ValueError as exc:
        raise DisputeError(f"{label} must be an ISO date/time") from exc
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return core.iso(parsed)


def _normalise_packet(raw: dict, ledger: dict | None = None) -> dict:
    if not isinstance(raw, dict):
        raise DisputeError("dispute input must be a JSON object")
    core._reject_secret_keys(raw, "dispute")
    unknown = sorted(set(raw) - PACKET_KEYS)
    if unknown:
        raise DisputeError("dispute input has unknown field(s): " + ", ".join(unknown))
    provider = _text(raw.get("provider"), "provider", 160)
    if not provider:
        raise DisputeError("provider is required")
    observations = []
    rows = raw.get("observations") or []
    if not isinstance(rows, list) or len(rows) > 1_000:
        raise DisputeError("observations must be a list with at most 1000 entries")
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            raise DisputeError(f"observations[{index}] must be an object")
        unknown_observation = sorted(set(row) - {"at", "kwh", "note", "evidence"})
        if unknown_observation:
            raise DisputeError(
                f"observations[{index}] has unknown field(s): "
                + ", ".join(unknown_observation)
            )
        observations.append(
            {
                "at": _datetime(row.get("at"), f"observations[{index}].at"),
                "kwh": core._number(
                    row["kwh"], f"observations[{index}].kwh", nonnegative=True
                )
                if row.get("kwh") not in (None, "")
                else None,
                "note": _text(row.get("note"), f"observations[{index}].note"),
                "evidence": _text(
                    row.get("evidence"), f"observations[{index}].evidence", 300
                ),
            }
        )
    currency = core._currency(
        raw.get("currency") or (ledger or {}).get("currency") or "EUR"
    )
    disputed = (
        core._number(raw.get("disputed_amount"), "disputed_amount", nonnegative=True)
        if raw.get("disputed_amount") not in (None, "")
        else None
    )
    quote = (
        core._number(
            raw.get("inspection_charge_quote"),
            "inspection_charge_quote",
            nonnegative=True,
        )
        if raw.get("inspection_charge_quote") not in (None, "")
        else None
    )
    return {
        "provider": provider,
        "distributor": _text(raw.get("distributor"), "distributor", 160),
        "cups": _text(raw.get("cups"), "cups", 40),
        "service_address": _text(raw.get("service_address"), "service_address", 240),
        "account_holder": _text(raw.get("account_holder"), "account_holder", 160),
        "bill_id": core._id(raw["bill_id"], "bill_id") if raw.get("bill_id") else "",
        "issue_summary": _text(raw.get("issue_summary"), "issue_summary", 2_000),
        "facts": _list_text(raw.get("facts"), "facts", maximum=50, limit=1_500),
        "observations": observations,
        "requested_actions": _list_text(
            raw.get("requested_actions"), "requested_actions", maximum=50, limit=1_000
        )
        or list(DEFAULT_ACTIONS),
        "disputed_amount": disputed,
        "currency": currency,
        "inspection_charge_quote": quote,
        "reply_deadline": (
            core._date_text(raw["reply_deadline"], "reply_deadline")
            if raw.get("reply_deadline")
            else ""
        ),
    }


def _derive(ledger: dict, *, as_of: datetime | None = None) -> dict:
    analysis = core.analyze(ledger, as_of=as_of)
    latest = analysis.get("latest_bill")
    provider = "electricity provider"
    facts = []
    observations = []
    disputed = None
    bill_id = ""
    if latest:
        provider_row = next(
            (row for row in ledger["providers"] if row["id"] == latest["provider_id"]),
            None,
        )
        provider = provider_row["name"] if provider_row else latest["provider_id"]
        bill_id = latest["id"]
        facts.append(
            f"The disputed bill is {latest['amount']:.2f} {latest['currency']} "
            f"for {latest['period_start']} to {latest['period_end']}."
        )
        disputed = float(latest["amount"])
    for absence in (analysis.get("consumption") or {}).get("absence_periods", []):
        if float(absence["kwh"]) <= 0.1:
            continue
        facts.append(
            f"El titular comunicó una ausencia entre {absence['start']} y {absence['end']} "
            f"({absence['label']}); los registros de consumo aportados siguen atribuyendo "
            f"{absence['kwh']} kWh."
        )
        observations.append(
            {
                "at": absence["start"],
                "kwh": absence["kwh"],
                "note": f"Consumption recorded during reported absence: {absence['label']}.",
                "evidence": f"absence:{absence['id']}",
            }
        )
    return _normalise_packet(
        {
            "provider": provider,
            "bill_id": bill_id,
            "issue_summary": (
                "Posible fallo de medida o del punto de suministro: saltan las protecciones "
                "y aparece consumo no explicado."
            ),
            "facts": facts,
            "observations": observations,
            "disputed_amount": disputed,
            "currency": ledger["currency"],
        },
        ledger,
    )


def _money(amount: object, currency: str) -> str:
    return (
        f"{float(str(amount)):,.2f} {currency}"
        if amount is not None
        else "not quantified"
    )


def render_packet(packet: dict, *, generated_at: str) -> dict:
    facts = packet["facts"] or [
        "No facts were supplied. Add dates, meter observations and invoice amounts."
    ]
    actions = packet["requested_actions"]
    lines = [
        "# Spanish electricity dispute packet",
        "",
        f"Generated: {generated_at}",
        "",
        "> Draft prepared from locally supplied records. This is not legal advice, and nothing has been sent.",
        "",
        "## Recipient",
        "",
        f"- Provider / retailer: {packet['provider']}",
        f"- Distributor: {packet['distributor'] or 'not identified'}",
        f"- CUPS: {packet['cups'] or 'not supplied'}",
        f"- Bill: {packet['bill_id'] or 'not supplied'}",
        f"- Disputed amount: {_money(packet['disputed_amount'], packet['currency'])}",
        f"- Inspection quote received: {_money(packet['inspection_charge_quote'], packet['currency'])}",
        "",
        "## Subject",
        "",
        "**Reclamación formal por continuidad del suministro, saltos de protecciones y posible error de medida**",
        "",
        "## Spanish draft",
        "",
        "Hola,",
        "",
        packet["issue_summary"]
        or "Necesito presentar una reclamación formal sobre el suministro eléctrico.",
        "",
        "Hechos:",
    ]
    lines += [f"{index}. {fact}" for index, fact in enumerate(facts, 1)]
    lines += [
        "",
        "Solicito:",
    ]
    lines += [f"{index}. {action}" for index, action in enumerate(actions, 1)]
    lines += [
        "",
        "Antes de aceptar cualquier visita o cargo, necesito confirmación escrita de:",
        "",
        "1. Quién solicita y realiza la inspección.",
        "2. El importe exacto y desglosado.",
        "3. La causa contractual o normativa que justificaría cobrarlo.",
        "4. Qué ocurre si la inspección confirma un fallo del contador, de la instalación de enlace o de la medida.",
        "5. Cómo se corrige y regulariza cualquier consumo facturado incorrectamente.",
        "",
        (
            "No autorizo ningún cargo adicional por esta gestión con este mensaje. "
            "Tampoco estoy rechazando una factura no discutida: estoy pidiendo que se investigue "
            "el importe y el consumo que considero incorrectos."
        ),
        "",
        "Quedo pendiente de la referencia de la reclamación y de una respuesta por escrito.",
        "",
        "Gracias.",
        "",
        "## Evidence requested from the company",
        "",
    ]
    lines += [f"- {item}" for item in EVIDENCE_REQUESTS]
    lines += [
        "",
        "## Owner evidence checklist",
        "",
        "- [ ] Invoice PDF and complete fee breakdown.",
        "- [ ] Consumption curves for every disputed day.",
        "- [ ] Meter serial, meter photos and reading dates.",
        "- [ ] Dated photos/video of the breaker panel in the off position.",
        "- [ ] Dates and times each protection tripped and which appliances were connected.",
        "- [ ] Trip dates and evidence that the property was empty.",
        "- [ ] App screenshots showing usage while the owner was away.",
        "- [ ] Written confirmation of the power increase and its effective date.",
        "- [ ] Previous bills used as the comparison baseline.",
        "- [ ] Claim reference, complaint dates and every provider response.",
        "",
        "## Practical next steps",
        "",
        "1. Reply in writing and ask the retailer to open a formal claim, not a discretionary paid service.",
        "2. Request the distributor inspection, written quote and legal basis before accepting a charge.",
        "3. Keep paying or reserving the undisputed portion; do not simply stop all payment without written advice.",
        "4. Ask for a payment plan if the disputed amount creates hardship.",
        "5. If unresolved, request the distributor's final report and escalate to the regional consumer service or the applicable consumer arbitration body.",
        "6. Keep this packet with the invoice, photos, meter data and every reply.",
        "",
        "## Official references to verify",
        "",
    ]
    lines += [f"- [{item['label']}]({item['url']})" for item in OFFICIAL_REFERENCES]
    lines += [
        "",
        "## Limits",
        "",
        "- A correctly functioning installation may still lead to a lawful inspection charge under some contracts.",
        "- Whether a charge is legal depends on the contract, the distributor's role, the actual fault and the written terms.",
        "- This packet records the owner's questions and evidence; it does not determine liability.",
        "",
    ]
    return {
        "packet": packet,
        "markdown": "\n".join(lines),
        "official_references": OFFICIAL_REFERENCES,
        "evidence_requests": EVIDENCE_REQUESTS,
        "generated_at": generated_at,
        "boundary": "Draft only; not sent, not legal advice, no payment authorization.",
    }


def create_dispute(
    root: str | Path | None,
    *,
    source: str | Path | None = None,
    as_of: datetime | None = None,
) -> dict:
    ledger = core.load_ledger(root)
    now = (as_of or core.utc_now()).astimezone(timezone.utc)
    if source:
        path = Path(source).expanduser()
        if not path.is_file():
            raise DisputeError(f"dispute input not found: {path.name}")
        if path.stat().st_size > core.MAX_INPUT_BYTES:
            raise DisputeError("dispute input is larger than 20 MB")
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise DisputeError(f"dispute input is not JSON: {exc}") from exc
        packet = _normalise_packet(raw, ledger)
    else:
        packet = _derive(ledger, as_of=now)
    rendered = render_packet(packet, generated_at=core.iso(now))
    with core.artifact_lock(root):
        destination = core.data_root(root) / "disputes"
        core._private_dir(destination)
        stem = "energy-dispute-" + now.strftime("%Y%m%dT%H%M%SZ")
        json_path = core._unique_path(destination, stem, ".json")
        md_path = json_path.with_suffix(".md")
        if md_path.exists():
            md_path = core._unique_path(destination, json_path.stem, ".md")
        core._atomic_json(json_path, rendered)
        core._atomic_text(md_path, rendered["markdown"])
        digest = hashlib.sha256(json_path.read_bytes()).hexdigest()
        index = core.data_root(root) / "artifacts" / "index.jsonl"
        core._private_dir(index.parent)
        with index.open("a", encoding="utf-8") as handle:
            handle.write(
                json.dumps(
                    {
                        "id": json_path.stem,
                        "kind": "energy_dispute",
                        "created_at": rendered["generated_at"],
                        "json": "$DATA/finance/disputes/" + json_path.name,
                        "markdown": "$DATA/finance/disputes/" + md_path.name,
                        "sha256": digest,
                    },
                    sort_keys=True,
                )
                + "\n"
            )
        index.chmod(0o600)
        return {
            "ok": True,
            "artifact_id": json_path.stem,
            "json": "$DATA/finance/disputes/" + json_path.name,
            "markdown": "$DATA/finance/disputes/" + md_path.name,
            "sha256": digest,
            "sent": False,
            "legal_advice": False,
        }
