from __future__ import annotations

import os
import json
from typing import Optional, List
from datetime import date
from decimal import Decimal

import pandas as pd
from dotenv import load_dotenv
from pydantic import BaseModel, Field, ValidationError, ConfigDict, field_validator

from langchain_openai import AzureChatOpenAI
from src.utils import load_keys, extract_text_from_pdf

# Load environment variables
load_dotenv()
os.environ["AZURE_OPENAI_KEY"] = load_keys()["openai"]
os.environ["AZURE_OPENAI_ENDPOINT"] = load_keys()["endpoint"]

# Initialize Azure OpenAI LLM
llm = AzureChatOpenAI(
    azure_deployment="gpt-4o-mini-WBMI1",
    api_key=os.getenv("AZURE_OPENAI_KEY"),
    api_version="2024-06-01",
    azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
    temperature=0
)

# ---------------------------
# Pydantic models
# ---------------------------

class ClaimRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    policy_number: Optional[str] = Field(None, alias="Policy Number")
    policy_type: Optional[str] = Field(None, alias="Policy Type")
    policy_effective: Optional[date] = Field(None, alias="Policy Effective")
    policy_term: Optional[str] = Field(None, alias="Policy Term")

    claim_number: str = Field(..., alias="Claim Number")
    claim_date: Optional[date] = Field(None, alias="Claim Date")
    loss_type: Optional[str] = Field(None, alias="Loss Type")
    description_of_loss: Optional[str] = Field(None, alias="Description of Loss")
    location_of_loss: Optional[str] = Field(None, alias="Location of Loss")

    loss_paid: Optional[Decimal] = Field(None, alias="Loss Paid", ge=0)
    expense_paid: Optional[Decimal] = Field(None, alias="Expense Paid", ge=0)
    medical_paid: Optional[Decimal] = Field(None, alias="Medical Paid", ge=0)
    total_incurred: Optional[Decimal] = Field(None, alias="Total Incurred", ge=0)

    claim_count: Optional[int] = Field(None, alias="Claim Count", ge=0)
    loss_year: Optional[int] = Field(None, alias="Loss Year")
    accident_date: Optional[date] = Field(None, alias="Accident Date")
    resolution_time: Optional[int] = Field(None, alias="Resolution Time", ge=0)

    @field_validator("claim_number")
    @classmethod
    def validate_claim_number(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Claim Number is required")
        return v.strip()

    @field_validator("loss_year")
    @classmethod
    def validate_loss_year(cls, v: Optional[int]) -> Optional[int]:
        if v is not None and (v < 1900 or v > 2100):
            raise ValueError("Loss Year is out of expected range")
        return v


class LossRunReport(BaseModel):
    model_config = ConfigDict(extra="forbid")
    claims: List[ClaimRecord] = Field(default_factory=list, alias="Claims")


# ---------------------------
# Extract text from PDF
# ---------------------------

pdf_path = r"Docs\ilovepdf_split-range\LOSSRUNREPORTS-14-15.pdf"
extracted_text = extract_text_from_pdf(pdf_path)

# ---------------------------
# Prompt
# ---------------------------

custom_prompt = """
You are an AI tasked with extracting specific details from a loss run report.

There can be multiple claims for the same policy. Extract ALL claims.
Do not use any external knowledge. Use only the provided text.

Return ONLY valid JSON in this exact structure:

{
  "Claims": [
    {
      "Policy Number": "string or null",
      "Policy Type": "string or null",
      "Policy Effective": "YYYY-MM-DD or null",
      "Policy Term": "string or null",
      "Claim Number": "string",
      "Claim Date": "YYYY-MM-DD or null",
      "Loss Type": "string or null",
      "Description of Loss": "string or null",
      "Location of Loss": "string or null",
      "Loss Paid": "number or null",
      "Expense Paid": "number or null",
      "Medical Paid": "number or null",
      "Total Incurred": "number or null",
      "Claim Count": "integer or null",
      "Loss Year": "integer or null",
      "Accident Date": "YYYY-MM-DD or null",
      "Resolution Time": "integer or null"
    }
  ]
}

Text:
{text}
"""

formatted_prompt = custom_prompt.format(text=extracted_text)

response = llm.invoke(formatted_prompt)
raw_content = response.content.strip()

# Clean markdown fences if present
if raw_content.startswith("```json"):
    raw_content = raw_content[7:]
if raw_content.endswith("```"):
    raw_content = raw_content[:-3]
raw_content = raw_content.strip()

# ---------------------------
# Validate with Pydantic
# ---------------------------

try:
    validated_report = LossRunReport.model_validate_json(raw_content)
except ValidationError as e:
    print("Validation failed:")
    print(e)
    raise

# ---------------------------
# Convert validated output to DataFrame
# ---------------------------

rows = [
    claim.model_dump(by_alias=True, mode="json")
    for claim in validated_report.claims
]

df = pd.DataFrame(rows)

print(df)

file_name = pdf_path.split("\\")[-1].split(".")[0] + "_loss_run_report.xlsx"
df.to_excel(file_name, index=False)
print(f"Data successfully saved to {file_name}")
from main import main


if __name__ == "__main__":
    main()
