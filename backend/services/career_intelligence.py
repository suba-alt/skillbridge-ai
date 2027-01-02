"""Database-backed career matching shared by the explorer and AI context."""

from services.readiness import calculate_readiness


def build_role_recommendations(cursor, student_skills, search=None, domain=None):
    """Return every matching catalogue role ranked by weighted skill overlap.

    The catalogue is the source of truth. This function intentionally has no
    hardcoded role list or result limit; callers may filter for presentation.
    """
    cursor.execute(
        """
        SELECT jr.id AS role_id, jr.role_name, jr.domain, jr.description,
               s.id AS skill_id, s.skill_name, s.category,
               COALESCE(rs.required_proficiency, 'Beginner') AS required_proficiency,
               COALESCE(rs.importance, 3) AS importance
        FROM job_roles jr
        LEFT JOIN role_skills rs ON rs.role_id = jr.id
        LEFT JOIN skills s ON s.id = rs.skill_id
        ORDER BY jr.role_name, s.skill_name
        """
    )
    rows = cursor.fetchall()
    normalized_search = (search or "").strip().lower()
    normalized_domain = (domain or "").strip().lower()
    role_map = {}
    for row in rows:
        role = role_map.setdefault(row["role_id"], {
            "role_id": row["role_id"],
            "role_name": row["role_name"],
            "domain": row.get("domain"),
            "description": row["description"],
            "required_skills": []
        })
        if row["skill_id"] is not None:
            role["required_skills"].append({
                "skill_id": row["skill_id"],
                "skill_name": row["skill_name"],
                "category": row["category"],
                "required_proficiency": row["required_proficiency"],
                "importance": int(row["importance"] or 3)
            })

    recommendations = []
    for role in role_map.values():
        if normalized_search and normalized_search not in role["role_name"].lower():
            continue
        if normalized_domain and normalized_domain != (role["domain"] or "").lower():
            continue

        required = role["required_skills"]
        readiness_result = calculate_readiness(required, student_skills)
        matched = readiness_result["matched_skills"]
        missing = readiness_result["missing_skills"]
        readiness = readiness_result["match_percentage"]
        required_ids = {int(item["skill_id"]) for item in required}
        additional = [
            item for item in student_skills
            if int(item["skill_id"]) not in required_ids
        ]
        recommendations.append({
            **role,
            "matched_skills": matched,
            "missing_skills": missing,
            "additional_skills": additional,
            "readiness_percentage": readiness,
            "relevance_score": round(readiness + min(len(matched), 5), 2),
            "required_count": len(required),
            "matched_count": len(matched),
            "missing_count": len(missing),
            "additional_count": len(additional),
            "recommended_priorities": [item["skill_name"] for item in missing]
        })

    recommendations.sort(
        key=lambda item: (
            item["readiness_percentage"],
            item["matched_count"],
            -item["missing_count"],
            item["role_name"].lower()
        ),
        reverse=True
    )
    return recommendations
