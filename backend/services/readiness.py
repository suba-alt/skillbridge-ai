"""Shared readiness calculations for role matching across the application."""


def calculate_readiness(required_skills, student_skills):
    """Calculate weighted readiness and return the matched requirements."""
    student_by_id = {int(skill["skill_id"]): skill for skill in student_skills}
    matched = [
        {
            **requirement,
            "proficiency_level": student_by_id[int(requirement["skill_id"])].get(
                "proficiency_level", "Beginner"
            ),
        }
        for requirement in required_skills
        if int(requirement["skill_id"]) in student_by_id
    ]
    missing = [
        requirement for requirement in required_skills
        if int(requirement["skill_id"]) not in student_by_id
    ]
    total_weight = sum(max(1, int(item.get("importance") or 3)) for item in required_skills)
    matched_weight = sum(max(1, int(item.get("importance") or 3)) for item in matched)
    percentage = round((matched_weight / total_weight) * 100, 2) if total_weight else 0
    return {
        "match_percentage": percentage,
        "total_required": len(required_skills),
        "matched_skills": matched,
        "missing_skills": missing,
    }
