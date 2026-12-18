import pytest
from pandera.errors import SchemaErrors

from acr.validate import validate


def test_valid_frame_passes(model_input):
    assert len(validate(model_input)) == len(model_input)


@pytest.mark.parametrize(
    ("column", "bad_value"),
    [
        ("age_at_index", 17),
        ("gender", "X"),
        ("hba1c_latest", 30.0),
        ("prior_emergency_2y", -1),
        ("outcome_acute_365d", 2),
    ],
)
def test_out_of_range_value_fails(model_input, column, bad_value):
    model_input.loc[0, column] = bad_value
    with pytest.raises(SchemaErrors):
        validate(model_input)


def test_duplicate_patient_fails(model_input):
    model_input.loc[1, "patient_id"] = model_input.loc[0, "patient_id"]
    with pytest.raises(SchemaErrors):
        validate(model_input)


def test_too_few_rows_fails(model_input):
    with pytest.raises(SchemaErrors):
        validate(model_input.head(500))
