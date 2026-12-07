"""Test Lab routes for schema inspection and deterministic synthetic CSV downloads."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse

from app.api.deps import require_roles
from app.models.user import User
from app.services.test_lab_service import DATA_DICTIONARY, DATASET_SPECS, build_dataset_csv

router = APIRouter(prefix="/test-lab", tags=["test-lab"])


@router.get("/datasets")
def list_test_datasets(
    _user: User = Depends(require_roles("viewer", "analyst", "admin")),
) -> dict[str, Any]:
    """List synthetic Test Lab datasets and authoritative CSV data dictionary."""
    return {
        "synthetic_disclosure": (
            "All Test Lab datasets are 100% synthetic and deterministically generated."
        ),
        "limits": {"max_csv_upload_bytes": 5 * 1024 * 1024, "max_csv_rows": 5000},
        "data_dictionary": DATA_DICTIONARY,
        "datasets": [
            {
                "id": s.id,
                "name": s.name,
                "category": s.category,
                "description": s.description,
                "row_count": s.row_count,
                "seed": s.seed,
                "expected_summary": s.expected_summary,
            }
            for s in DATASET_SPECS.values()
        ],
    }


@router.get("/datasets/{dataset_id}/download")
def download_test_dataset(
    dataset_id: str,
    _user: User = Depends(require_roles("viewer", "analyst", "admin")),
) -> StreamingResponse:
    """Download a deterministic synthetic CSV file or template matching backend schema."""
    try:
        csv_text, filename = build_dataset_csv(dataset_id)
    except KeyError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Dataset not found"
        ) from exc

    return StreamingResponse(
        iter([csv_text]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
