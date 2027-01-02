
from urllib.parse import quote, urlparse


RESOURCE_CATALOG = {
    "python": ("Python Tutorial", "Python.org", "https://docs.python.org/3/tutorial/"),
    "java": ("Learn Java", "Dev.java", "https://dev.java/learn/"),
    "javascript": ("JavaScript Guide", "MDN", "https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide"),
    "html": ("HTML guides", "MDN", "https://developer.mozilla.org/en-US/docs/Web/HTML"),
    "css": ("CSS guides", "MDN", "https://developer.mozilla.org/en-US/docs/Web/CSS"),
    "react": ("Learn React", "React.dev", "https://react.dev/learn"),
    "typescript": ("TypeScript Handbook", "TypeScript", "https://www.typescriptlang.org/docs/handbook/intro.html"),
    "sql": ("SQL documentation", "PostgreSQL", "https://www.postgresql.org/docs/current/tutorial.html"),
    "machine learning": ("Getting Started with scikit-learn", "scikit-learn", "https://scikit-learn.org/stable/getting_started.html"),
    "deep learning": ("Deep Learning Tutorials", "PyTorch", "https://pytorch.org/tutorials/"),
    "generative ai": ("Generative AI documentation", "Google AI", "https://ai.google.dev/gemini-api/docs"),
    "ai agents": ("Agents documentation", "LangChain", "https://python.langchain.com/docs/concepts/agents/"),
    "langchain": ("LangChain documentation", "LangChain", "https://python.langchain.com/docs/introduction/"),
    "docker": ("Get started with Docker", "Docker", "https://docs.docker.com/get-started/"),
    "git": ("Git documentation", "Git", "https://git-scm.com/doc"),
    "linux": ("Linux documentation", "Linux kernel", "https://www.kernel.org/doc/html/latest/"),
    "aws": ("AWS documentation", "AWS", "https://docs.aws.amazon.com/"),
    "kubernetes": ("Kubernetes documentation", "Kubernetes", "https://kubernetes.io/docs/home/"),
    "figma": ("Figma learn", "Figma", "https://help.figma.com/hc/en-us/categories/14563969806359-Learn-design"),
}


def is_valid_resource_url(url):
    parsed = urlparse(url)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def _difficulty(skill):
    return (
        skill.get("required_proficiency")
        or skill.get("proficiency_level")
        or "Beginner"
    )


def get_learning_recommendations(missing_skills):
    """Return transparent recommendations from verified URLs only."""
    recommendations = []
    for skill in missing_skills:
        skill_name = skill["skill_name"] if isinstance(skill, dict) else str(skill)
        title, provider, url = RESOURCE_CATALOG.get(
            skill_name.strip().lower(),
            (
                f"Search verified resources for {skill_name}",
                "Web search",
                "https://www.google.com/search?q="
                + quote(f"{skill_name} official documentation tutorial")
            )
        )
        if not is_valid_resource_url(url):
            continue
        recommendations.append({
            "skill": skill_name,
            "title": title,
            "provider": provider,
            "difficulty": _difficulty(skill) if isinstance(skill, dict) else "Beginner",
            "url": url,
            "resource_url": url,
            "source": "rule-based-verified-resource"
        })
    return recommendations
