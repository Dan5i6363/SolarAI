from analytics.recommendations import generate_recommendations

def test_recommendations_shading():
    res = {"primary_cause": {"name": "POSSIBLE PARTIAL SHADING"}}
    recs = generate_recommendations(res)
    assert len(recs) == 2
    assert recs[0]["priority"] == "MEDIUM"

def test_recommendations_short_circuit():
    res = {"primary_cause": {"name": "POSSIBLE SHORT-CIRCUIT CONDITION"}}
    recs = generate_recommendations(res)
    assert len(recs) == 1
    assert recs[0]["priority"] == "CRITICAL"
    assert recs[0]["requires_human_verification"] == True
