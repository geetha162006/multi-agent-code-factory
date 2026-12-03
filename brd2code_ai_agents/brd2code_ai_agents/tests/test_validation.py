import pytest
from app.schemas import RequirementSet, Requirement, SourceRef, InterfaceSpec, FunctionSpec, Parameter
from app.validation import validate_requirement_set

def test_requirement_gate_rejects_missing_interface():
    r=Requirement(requirement_id="REQ-001", type="functional", statement="Calculate total",
        sources=[SourceRef(section_id="S1",source_quote="Calculate total")], traceability="verified")
    rs=RequirementSet(run_id="x",requirements=[r],interface=None,issues=[])
    with pytest.raises(ValueError): validate_requirement_set(rs)

def test_requirement_gate_accepts_valid_minimal_spec():
    r=Requirement(requirement_id="REQ-001", type="functional", statement="Calculate total",
        sources=[SourceRef(section_id="S1",source_quote="Calculate total")], traceability="verified")
    fn=FunctionSpec(name="calculate_total",parameters=[Parameter(name="value",type="float")],return_type="float")
    rs=RequirementSet(run_id="x",requirements=[r],interface=InterfaceSpec(functions=[fn]),issues=[])
    assert validate_requirement_set(rs)
