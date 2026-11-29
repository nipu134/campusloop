"""Strategy pattern: each role has its own borrowing limit and fine rule."""
import pytest

from services import (ResearcherFinePolicy, StudentFinePolicy, TeacherFinePolicy,
                      ValidationError, get_fine_policy)


@pytest.mark.parametrize("late,expected", [(-2, 0), (0, 0), (1, 10), (5, 50)])
def test_student_fine(late, expected):
    assert StudentFinePolicy().calculate(late) == expected


@pytest.mark.parametrize("late,expected", [(0, 0), (3, 0), (4, 5), (10, 35)])
def test_teacher_fine_has_three_day_grace(late, expected):
    assert TeacherFinePolicy().calculate(late) == expected


@pytest.mark.parametrize("late,expected", [(0, 0), (1, 7), (10, 70), (100, 500)])
def test_researcher_fine_is_capped(late, expected):
    assert ResearcherFinePolicy().calculate(late) == expected


@pytest.mark.parametrize("role,cls,max_days", [
    ("student", StudentFinePolicy, 7),
    ("teacher", TeacherFinePolicy, 14),
    ("researcher", ResearcherFinePolicy, 30),
])
def test_policy_lookup(role, cls, max_days):
    policy = get_fine_policy(role)
    assert isinstance(policy, cls)
    assert policy.max_days == max_days


def test_unknown_role_rejected():
    with pytest.raises(ValidationError):
        get_fine_policy("guest")
