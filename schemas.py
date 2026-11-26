from pydantic import BaseModel, Field


class AnalyzeRequest(BaseModel):
    patient_name: str = Field(..., min_length=1, description="Full name of the patient")
    instruction: str = Field(
        ...,
        min_length=3,
        description="Free-text prescription prompt from the clinician",
    )


class PrescriptionDraft(BaseModel):
    is_valid_in_db: bool = Field(
        ...,
        description="True ONLY if an in-stock matching medicine or generic equivalent exists in the database.",
    )
    medicine_id: int | None = Field(
        default=None,
        description="The exact medicine_id from the database, or None if unavailable.",
    )
    matched_brand_and_generic: str | None = Field(
        default=None,
        description="Formatted as 'Brand Name (Generic Name) Strength Form', or None if not found.",
    )
    dosage_instructions: str = Field(
        ...,
        description="Clear clinical dosage instructions parsed from the prompt (e.g., '1 tablet twice daily after food').",
    )
    quantity: int = Field(
        ...,
        ge=1,
        description="Total numeric quantity of units/tablets/inhalers to dispense.",
    )
    start_date: str = Field(
        ...,
        description="Resolved start date in strict YYYY-MM-DD format.",
    )
    agent_note: str = Field(
        ...,
        description="Explanation of database verification, stock check, generic substitution (if applied), or rejection reason.",
    )


class ConfirmPrescriptionRequest(BaseModel):
    patient_name: str
    medicine_id: int
    dosage_instructions: str
    quantity: int
    start_date: str