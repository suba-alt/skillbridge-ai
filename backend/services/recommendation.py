
def get_learning_recommendations(missing_skills):

    recommendations = []

    for skill in missing_skills:

        skill_name = (
            skill["skill_name"]
            if isinstance(skill, dict)
            else str(skill)
        )

        recommendations.append({
            "skill": skill_name,
            "resource_url": (
                "https://www.google.com/search?q="
                + skill_name.replace(" ", "+")
                + "+tutorial"
            )
        })

    return recommendations
