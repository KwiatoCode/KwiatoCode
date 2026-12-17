"""Public bibliographic records; no student data or mathematical approval."""
import re
import unicodedata
from datetime import date, datetime
from typing import Annotated, Literal, Self
from urllib.parse import unquote, urlsplit
from zoneinfo import ZoneInfo

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator

Kind = Literal["INFORMATOR", "ARKUSZ", "ZASADY"]
SOURCE_ID = r"^[a-z0-9]+(?:-[a-z0-9]+)*$"


def plain(value: str) -> str:
    if value != value.strip() or not value or any(
        unicodedata.category(c).startswith("C") or c in "<>" for c in value
    ):
        raise ValueError("Expected plain text")
    return value


def official_url(value: str) -> str:
    # Bibliographic links only: runtime never downloads user-provided URLs.
    if not re.fullmatch(r"https://[A-Za-z0-9./_%?=&,+-]+", value):
        raise ValueError("Invalid source URL")
    url = urlsplit(value)
    decoded = value
    for _ in range(4):
        if re.search(r"%(?![0-9A-Fa-f]{2})", decoded):
            raise ValueError("Invalid URL encoding")
        expanded = unquote(decoded, errors="strict")
        if expanded == decoded:
            break
        decoded = expanded
    if ("%" in decoded or ".." in decoded or "\\" in decoded
            or any(unicodedata.category(c).startswith("C") or c in "<>" for c in decoded)):
        raise ValueError("Invalid source path")
    official_oke = {
        "oke.wroc.pl", "www.oke.wroc.pl", "oke.lomza.pl", "www.oke.lomza.pl",
        "oke.waw.pl", "www.oke.waw.pl", "oke.poznan.pl", "www.oke.poznan.pl",
        "oke.jaworzno.pl", "www.oke.jaworzno.pl",
    }
    valid_path = (
        url.netloc in {"cke.gov.pl", "www.cke.gov.pl"} and url.path.startswith("/images/")
        or url.netloc == "bip.cke.gov.pl" and url.path.startswith(("/artykul/", "/attachments/download/"))
        or url.netloc == "egzaminy.gov.pl" and url.path.startswith("/cke/")
        or url.netloc in official_oke and url.path.startswith("/")
    )
    if not valid_path:
        raise ValueError("Expected an official CKE or OKE URL")
    return value


def iso_date(value: str) -> str:
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise ValueError("Invalid date")
    if not date(2023, 1, 1) <= date.fromisoformat(value) <= datetime.now(ZoneInfo("Europe/Warsaw")).date():
        raise ValueError("Invalid observation date")
    return value


Plain = Annotated[str, AfterValidator(plain)]
OfficialURL = Annotated[str, Field(max_length=600), AfterValidator(official_url)]
ObservedDate = Annotated[str, AfterValidator(iso_date)]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class SourceRecord(StrictModel):
    id: str = Field(min_length=3, max_length=80, pattern=SOURCE_ID)
    revision: int = Field(ge=1, le=100)
    title: Plain = Field(max_length=180)
    description: Plain = Field(max_length=500)
    kind: Kind
    formula: Literal["2002", "2015", "2023"]
    level: Literal["BASIC"]
    year: int = Field(ge=2002, le=2100)
    tags: list[Annotated[Plain, Field(max_length=50)]] = Field(min_length=1, max_length=10)
    source_url: OfficialURL
    landing_url: OfficialURL
    retrieved_on: ObservedDate
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    size_bytes: int = Field(ge=10, le=20000000)

    @model_validator(mode="after")
    def distinct_tags(self) -> Self:
        if len(set(self.tags)) != len(self.tags):
            raise ValueError("Duplicate tags")
        return self


class Catalog(StrictModel):
    schema_version: Literal["cke-catalog-v1"] = "cke-catalog-v1"
    records: list[SourceRecord] = Field(max_length=1000)

    @model_validator(mode="after")
    def history(self) -> Self:
        histories: dict[str, list[SourceRecord]] = {}
        for row in self.records:
            histories.setdefault(row.id, []).append(row)
        for versions in histories.values():
            versions.sort(key=lambda row: row.revision)
            if [row.revision for row in versions] != list(range(1, len(versions) + 1)):
                raise ValueError("Non-contiguous or duplicate revisions")
            if [row.retrieved_on for row in versions] != sorted(row.retrieved_on for row in versions):
                raise ValueError("Observation dates must not go backwards")
            if any((row.kind, row.formula, row.level, row.year) !=
                   (versions[0].kind, versions[0].formula, versions[0].level, versions[0].year)
                   for row in versions):
                raise ValueError("A revision cannot change document identity")
        return self


class SourcePage(StrictModel):
    schema_version: Literal["cke-source-page-v1"] = "cke-source-page-v1"
    catalog_sha256: str
    items: list[SourceRecord]
    total: int
    offset: int
    limit: Literal[10] = 10
    q: str
    kind: Kind | None
    year: int | None


class SourceHistory(StrictModel):
    schema_version: Literal["cke-source-history-v1"] = "cke-source-history-v1"
    catalog_sha256: str
    source_id: str
    versions: list[SourceRecord]
