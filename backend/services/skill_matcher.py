
def calculate_skill_match(required_skills, student_skills):

    student_skill_ids = {
        int(skill["skill_id"])
        for skill in student_skills
    }

    matched = []
    missing = []

    for skill in required_skills:
        skill_id = int(skill["skill_id"])

        if skill_id in student_skill_ids:
            matched.append(skill)
        else:
            missing.append(skill)

    total = len(required_skills)

    percentage = (
        round((len(matched) / total) * 100, 2)
        if total > 0 else 0
    )

    return {
        "match_percentage": percentage,
        "total_required": total,
        "matched_skills": matched,
        "missing_skills": missing
    }
