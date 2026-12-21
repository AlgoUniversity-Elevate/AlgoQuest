from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictInt,
    StrictStr,
    field_validator,
    model_validator,
)


class StrictSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")


class FlashcardItem(StrictSchema):
    front: StrictStr = Field(min_length=1)
    back: StrictStr = Field(min_length=1)

    @field_validator("front", "back")
    @classmethod
    def validate_text(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Text cannot be empty")
        return value


class FlashcardsResponse(StrictSchema):
    flashcards: list[FlashcardItem] = Field(min_length=5, max_length=10)


class QuizQuestion(StrictSchema):
    question: StrictStr = Field(min_length=1)
    question_type: Literal["mcq", "true_false"]
    options: list[StrictStr] = Field(min_length=2)
    correct_answer: StrictInt
    explanation: StrictStr = Field(min_length=1)

    @field_validator("question", "explanation")
    @classmethod
    def validate_text(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Text cannot be empty")
        return value

    @field_validator("options")
    @classmethod
    def validate_options(cls, options):
        options = [option.strip() for option in options]

        if any(not option for option in options):
            raise ValueError("Options cannot be empty")

        return options

    @model_validator(mode="after")
    def validate_question(self):
        expected_count = 2 if self.question_type == "true_false" else 4

        if len(self.options) != expected_count:
            raise ValueError(
                f"{self.question_type} questions require "
                f"exactly {expected_count} options"
            )

        if not 0 <= self.correct_answer < len(self.options):
            raise ValueError("Correct answer index is out of range")

        return self


class QuizResponse(StrictSchema):
    questions: list[QuizQuestion] = Field(min_length=10, max_length=10)
