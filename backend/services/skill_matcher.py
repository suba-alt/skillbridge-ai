
from services.readiness import calculate_readiness


def calculate_skill_match(required_skills, student_skills):
    return calculate_readiness(required_skills, student_skills)
