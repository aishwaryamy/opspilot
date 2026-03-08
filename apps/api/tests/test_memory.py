from app.services.memory import normalize_key

def test_normalize_preference_key():
    assert normalize_key("user_preference") == "communication_preference"
    assert normalize_key("preference") == "communication_preference"

def test_normalize_goal_key():
    assert normalize_key("goal") == "user_goal"
    assert normalize_key("career") == "career_goal"
