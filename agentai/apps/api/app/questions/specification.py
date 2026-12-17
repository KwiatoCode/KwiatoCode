from typing import Literal, Self
from pydantic import BaseModel, ConfigDict, Field, model_validator


class LinearEquationSpec(BaseModel):
    """Typed coefficients for the existing template. Never executable code."""
    model_config = ConfigDict(extra="forbid", strict=True)
    kind: Literal["LINEAR_EQUATION"]
    variable: Literal["x"]
    domain: Literal["REAL"]
    a: int = Field(ge=-9, le=9)
    b: int = Field(ge=-9, le=9)
    c: int = Field(ge=-99, le=99)

    @model_validator(mode="after")
    def supported_template(self) -> Self:
        if self.a == 0 or self.b == 0:
            raise ValueError("Template v1 requires nonzero a and b")
        return self
