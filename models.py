from datetime import datetime

from pydantic import BaseModel, Field, ValidationError, model_validator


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


def parse_articles(raw_json: str) -> list[Article]:
    feed = NewsFeed.model_validate_json(raw_json)
    articles = []

    for raw in feed.articles:
        try:
            articles.append(Article.model_validate(raw))
        except ValidationError as error:
            print(f"SKIPPED article {raw.get('id')}: {error}")

    if feed.articles and not articles:
        raise ValueError("Every article failed. Did ESPN change its format?")

    return articles