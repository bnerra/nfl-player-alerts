import re
from datetime import datetime

from pydantic import AliasPath, BaseModel, Field, ValidationError, model_validator


class Category(BaseModel):
    type: str
    athlete_id: int | None = Field(default=None, alias="athleteId")

    @model_validator(mode="after")
    def athlete_needs_id(self):
        if self.type == "athlete" and self.athlete_id is None:
            raise ValueError("athlete tag has no athleteId")
        return self


class Article(BaseModel):
    id: int
    headline: str
    published: datetime
    url: str | None = Field(default=None, validation_alias=AliasPath("links", "web", "href"))
    categories: list[Category] = []

    @property
    def athlete_ids(self) -> set[int]:
        return {
            c.athlete_id
            for c in self.categories
            if c.type == "athlete" and c.athlete_id is not None
        }


class NewsFeed(BaseModel):
    articles: list[dict]


def parse_articles(news: dict) -> list[Article]:
    feed = NewsFeed.model_validate(news)
    articles = []

    for raw in feed.articles:
        try:
            articles.append(Article.model_validate(raw))
        except ValidationError as error:
            print(f"SKIPPED article {raw.get('id')}: {error}")

    if feed.articles and not articles:
        raise ValueError("Every article failed. Did ESPN change its format?")

    return articles

ATHLETE_ID_PATTERN = re.compile(r"/id/(\d+)/")


class Link(BaseModel):
    href: str


class InjuredAthlete(BaseModel):
    displayName: str
    links: list[Link]


class InjuryType(BaseModel):
    abbreviation: str


class InjuryDetails(BaseModel):
    type: str | None = None
    returnDate: str | None = None


class Injury(BaseModel):
    status: str
    date: datetime
    shortComment: str = ""
    athlete: InjuredAthlete
    type: InjuryType
    details: InjuryDetails | None = None

    @property
    def athlete_id(self) -> int | None:
        for link in self.athlete.links:
            match = ATHLETE_ID_PATTERN.search(link.href)
            if match:
                return int(match.group(1))
        return None


class TeamInjuries(BaseModel):
    injuries: list[dict]


class InjuryFeed(BaseModel):
    injuries: list[TeamInjuries]


def parse_injuries(feed: dict) -> dict[int, Injury]:
    teams = InjuryFeed.model_validate(feed)
    by_athlete = {}

    for team in teams.injuries:
        for raw in team.injuries:
            try:
                injury = Injury.model_validate(raw)
            except ValidationError as error:
                print(f"SKIPPED injury {raw.get('id')}: {error}")
                continue
            if injury.athlete_id is not None:
                by_athlete[injury.athlete_id] = injury

    if not by_athlete:
        raise ValueError("No injuries parsed. Did ESPN change its format?")

    return by_athlete