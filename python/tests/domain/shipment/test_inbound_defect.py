import pytest

from domain.shipment.inbound_defect import InboundDefectError, extract_defect_skus

DEFECT_PROBLEM = {
    "severity": "ERROR",
    "code": "FBA_INB_0054",
    "details": "There's an input error with the resource 'DL-H48F-39WT'.",
    "message": "ERROR: A problem was flagged for this item on another shipment. "
    "This defect will need to be resolved before the this item can be sent to Amazon.",
}


def test_extracts_sku_from_fba_inb_0054():
    assert extract_defect_skus([DEFECT_PROBLEM]) == ["DL-H48F-39WT"]


def test_ignores_other_problem_codes():
    other = {**DEFECT_PROBLEM, "code": "FBA_INB_0004"}
    assert extract_defect_skus([other]) == []


def test_collects_every_sku_without_duplicates():
    second = {**DEFECT_PROBLEM, "details": "There's an input error with the resource 'SKU-20260921152315'."}
    problems = [DEFECT_PROBLEM, second, DEFECT_PROBLEM]
    assert extract_defect_skus(problems) == ["DL-H48F-39WT", "SKU-20260921152315"]


def test_error_names_skus_and_where_to_resolve():
    error = InboundDefectError(["DL-H48F-39WT"])

    assert isinstance(error, RuntimeError)
    assert error.skus == ["DL-H48F-39WT"]
    assert "DL-H48F-39WT" in str(error)
    assert "inboundperformancedashboard" in str(error)
    assert "/resolve-inbound-defect" in str(error)


def test_wait_operation_raises_defect_error(mocker):
    from infrastructure.amazon.inbound_plan_creator import InboundPlanCreator

    response = mocker.Mock()
    response.json.return_value = {"operationStatus": "FAILED", "operationProblems": [DEFECT_PROBLEM]}
    mocker.patch("infrastructure.amazon.inbound_plan_creator.httpx.get", return_value=response)

    with pytest.raises(InboundDefectError) as raised:
        InboundPlanCreator("token")._wait_operation("op-1")

    assert raised.value.skus == ["DL-H48F-39WT"]


def test_wait_operation_keeps_generic_error_for_other_failures(mocker):
    from infrastructure.amazon.inbound_plan_creator import InboundPlanCreator

    response = mocker.Mock()
    response.json.return_value = {
        "operationStatus": "FAILED",
        "operationProblems": [{**DEFECT_PROBLEM, "code": "FBA_INB_0004"}],
    }
    mocker.patch("infrastructure.amazon.inbound_plan_creator.httpx.get", return_value=response)

    with pytest.raises(RuntimeError) as raised:
        InboundPlanCreator("token")._wait_operation("op-1")

    assert not isinstance(raised.value, InboundDefectError)
