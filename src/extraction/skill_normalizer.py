# =============================================================================
# Setu — Skill Alias Normalizer
# =============================================================================
# Maps the wild variety of skill naming in Indian resumes to canonical forms.
# E.g., "ReactJS", "React.js", "React JS" → "React"
#
# UNIQUENESS: Unlike typical ATS keyword matching, Setu normalizes BEFORE
# scoring so that "ReactJS" and "React.js" don't count as two separate skills,
# and don't miss a match against a JD that says "React".
# =============================================================================

import re
import logging
from typing import Dict, List

logger = logging.getLogger(__name__)

# Comprehensive skill alias mapping: {alias_lowercase: canonical_name}
# Covers 100+ common aliases across Indian tech resumes
SKILL_ALIASES: Dict[str, str] = {
    # --- JavaScript Ecosystem ---
    "reactjs": "React", "react.js": "React", "react js": "React",
    "react": "React", "react.js/jsx": "React",
    "nextjs": "Next.js", "next.js": "Next.js", "next js": "Next.js",
    "vuejs": "Vue.js", "vue.js": "Vue.js", "vue": "Vue.js", "vue js": "Vue.js",
    "angularjs": "Angular", "angular.js": "Angular", "angular": "Angular",
    "angular js": "Angular", "angular 2+": "Angular",
    "nodejs": "Node.js", "node.js": "Node.js", "node": "Node.js",
    "node js": "Node.js",
    "expressjs": "Express.js", "express.js": "Express.js", "express": "Express.js",
    "javascript": "JavaScript", "java script": "JavaScript", "js": "JavaScript",
    "typescript": "TypeScript", "type script": "TypeScript", "ts": "TypeScript",
    "jquery": "jQuery", "j query": "jQuery",
    "redux": "Redux", "react redux": "Redux",
    "webpack": "Webpack", "web pack": "Webpack",
    "nestjs": "NestJS", "nest.js": "NestJS",
    
    # --- Python Ecosystem ---
    "python": "Python", "python3": "Python", "python 3": "Python",
    "python 3.x": "Python", "python2": "Python", "python 2": "Python",
    "django": "Django", "django rest framework": "Django REST Framework",
    "drf": "Django REST Framework",
    "flask": "Flask", "flask api": "Flask",
    "fastapi": "FastAPI", "fast api": "FastAPI", "fast-api": "FastAPI",
    "pandas": "Pandas", "numpy": "NumPy", "scipy": "SciPy",
    "matplotlib": "Matplotlib", "seaborn": "Seaborn",
    "scikit-learn": "Scikit-learn", "sklearn": "Scikit-learn",
    "scikit learn": "Scikit-learn",
    "streamlit": "Streamlit",
    "celery": "Celery",
    
    # --- Java Ecosystem ---
    "java": "Java", "java 8": "Java", "java 11": "Java", "java 17": "Java",
    "core java": "Java",
    "spring": "Spring", "spring framework": "Spring",
    "spring boot": "Spring Boot", "springboot": "Spring Boot",
    "spring cloud": "Spring Cloud", "spring mvc": "Spring MVC",
    "hibernate": "Hibernate",
    "maven": "Maven", "gradle": "Gradle",
    "kotlin": "Kotlin",
    
    # --- AI/ML ---
    "machine learning": "Machine Learning", "ml": "Machine Learning",
    "deep learning": "Deep Learning", "dl": "Deep Learning",
    "artificial intelligence": "Artificial Intelligence", "ai": "Artificial Intelligence",
    "a.i.": "Artificial Intelligence",
    "natural language processing": "NLP", "nlp": "NLP",
    "computer vision": "Computer Vision", "cv": "Computer Vision",
    "tensorflow": "TensorFlow", "tensor flow": "TensorFlow", "tf": "TensorFlow",
    "pytorch": "PyTorch", "py torch": "PyTorch", "torch": "PyTorch",
    "keras": "Keras",
    "opencv": "OpenCV", "open cv": "OpenCV",
    "hugging face": "Hugging Face", "huggingface": "Hugging Face",
    "transformers": "Transformers",
    "llm": "LLM", "large language model": "LLM",
    "generative ai": "Generative AI", "gen ai": "Generative AI",
    "genai": "Generative AI",
    "langchain": "LangChain",
    "data science": "Data Science",
    "data analytics": "Data Analytics", "data analysis": "Data Analytics",
    
    # --- Cloud ---
    "aws": "AWS", "amazon web services": "AWS",
    "gcp": "GCP", "google cloud platform": "GCP", "google cloud": "GCP",
    "azure": "Azure", "microsoft azure": "Azure", "ms azure": "Azure",
    "cloud computing": "Cloud Computing",
    "ec2": "AWS EC2", "s3": "AWS S3", "lambda": "AWS Lambda",
    "sagemaker": "AWS SageMaker",
    
    # --- DevOps & Infra ---
    "docker": "Docker", "docker compose": "Docker Compose",
    "kubernetes": "Kubernetes", "k8s": "Kubernetes",
    "terraform": "Terraform", "ansible": "Ansible",
    "jenkins": "Jenkins", "gitlab ci": "GitLab CI",
    "github actions": "GitHub Actions",
    "ci/cd": "CI/CD", "cicd": "CI/CD", "ci cd": "CI/CD",
    "devops": "DevOps", "dev ops": "DevOps",
    "argocd": "ArgoCD", "argo cd": "ArgoCD",
    "helm": "Helm", "istio": "Istio",
    "prometheus": "Prometheus", "grafana": "Grafana",
    "elk": "ELK Stack", "elk stack": "ELK Stack",
    "datadog": "Datadog",
    "nginx": "Nginx", "apache": "Apache",
    "linux": "Linux", "ubuntu": "Linux", "centos": "Linux",
    
    # --- Databases ---
    "sql": "SQL", "structured query language": "SQL",
    "mysql": "MySQL", "my sql": "MySQL",
    "postgresql": "PostgreSQL", "postgres": "PostgreSQL", "psql": "PostgreSQL",
    "mongodb": "MongoDB", "mongo": "MongoDB", "mongo db": "MongoDB",
    "redis": "Redis",
    "elasticsearch": "Elasticsearch", "elastic search": "Elasticsearch",
    "cassandra": "Cassandra", "dynamodb": "DynamoDB",
    "oracle": "Oracle DB", "oracle db": "Oracle DB",
    "sqlite": "SQLite", "firebase": "Firebase",
    "neo4j": "Neo4j",
    
    # --- Other Languages ---
    "c++": "C++", "cpp": "C++", "c plus plus": "C++",
    "c#": "C#", "csharp": "C#", "c sharp": "C#",
    "c language": "C", "c programming": "C",
    "golang": "Go", "go lang": "Go", "go": "Go",
    "rust": "Rust", "rustlang": "Rust",
    "r": "R", "r programming": "R",
    "scala": "Scala", "ruby": "Ruby", "ruby on rails": "Ruby on Rails",
    "rails": "Ruby on Rails", "php": "PHP", "perl": "Perl",
    "swift": "Swift", "objective-c": "Objective-C",
    
    # --- Mobile ---
    "android": "Android", "android sdk": "Android",
    "ios": "iOS", "ios development": "iOS",
    "flutter": "Flutter", "dart": "Dart",
    "react native": "React Native", "react-native": "React Native",
    "jetpack compose": "Jetpack Compose", "swiftui": "SwiftUI",
    
    # --- Data Tools ---
    "apache spark": "Apache Spark", "spark": "Apache Spark", "pyspark": "PySpark",
    "hadoop": "Hadoop", "hive": "Hive", "presto": "Presto",
    "airflow": "Apache Airflow", "apache airflow": "Apache Airflow",
    "kafka": "Apache Kafka", "apache kafka": "Apache Kafka",
    "rabbitmq": "RabbitMQ", "rabbit mq": "RabbitMQ",
    "tableau": "Tableau", "power bi": "Power BI", "powerbi": "Power BI",
    "looker": "Looker", "metabase": "Metabase",
    "dbt": "dbt",
    
    # --- API & Protocols ---
    "rest": "REST API", "rest api": "REST API", "restful": "REST API",
    "restful api": "REST API",
    "graphql": "GraphQL", "graph ql": "GraphQL",
    "grpc": "gRPC", "websocket": "WebSocket", "websockets": "WebSocket",
    
    # --- Testing ---
    "junit": "JUnit", "pytest": "pytest", "jest": "Jest",
    "selenium": "Selenium", "cypress": "Cypress",
    "mocha": "Mocha", "jasmine": "Jasmine",
    "postman": "Postman",
    
    # --- Version Control & Tools ---
    "git": "Git", "github": "GitHub", "gitlab": "GitLab",
    "bitbucket": "Bitbucket", "svn": "SVN",
    "jira": "JIRA", "confluence": "Confluence",
    "figma": "Figma", "sketch": "Sketch",
    "vs code": "VS Code", "visual studio code": "VS Code",
    
    # --- Frontend ---
    "html": "HTML", "html5": "HTML",
    "css": "CSS", "css3": "CSS",
    "sass": "SASS", "scss": "SASS", "less": "LESS",
    "tailwind": "Tailwind CSS", "tailwind css": "Tailwind CSS",
    "tailwindcss": "Tailwind CSS",
    "bootstrap": "Bootstrap", "material ui": "Material UI",
    "material-ui": "Material UI", "mui": "Material UI",
    "styled components": "Styled Components",
    "d3": "D3.js", "d3.js": "D3.js",
    
    # --- Methodologies ---
    "agile": "Agile", "scrum": "Scrum", "kanban": "Kanban",
    "microservices": "Microservices", "micro services": "Microservices",
    "system design": "System Design",
    "design patterns": "Design Patterns",
    "data structures": "Data Structures", "dsa": "DSA",
    "data structures and algorithms": "DSA",
    "oops": "OOP", "oop": "OOP", "object oriented programming": "OOP",
}

# Build reverse lookup: canonical -> set of aliases
_CANONICAL_SKILLS = set(SKILL_ALIASES.values())


def normalize_skill(skill: str) -> str:
    """Normalize a single skill name to its canonical form.
    
    Args:
        skill: Raw skill string from resume
        
    Returns:
        Canonical skill name, or original if no alias found
    """
    if not skill:
        return skill
    
    cleaned = skill.strip().lower()
    
    # Remove common suffixes/prefixes
    cleaned = re.sub(r'\s*\(.*?\)\s*', '', cleaned)  # Remove parentheticals
    cleaned = cleaned.strip(' .,;:-')
    
    # Direct alias lookup
    if cleaned in SKILL_ALIASES:
        return SKILL_ALIASES[cleaned]
    
    # Try without dots/special chars
    no_dots = cleaned.replace('.', '').replace('-', ' ').replace('_', ' ')
    if no_dots in SKILL_ALIASES:
        return SKILL_ALIASES[no_dots]
    
    # If the original looks like a known canonical form (case-insensitive)
    for canonical in _CANONICAL_SKILLS:
        if cleaned == canonical.lower():
            return canonical
    
    # Return title-cased original
    return skill.strip()


def normalize_skills(skills: List[str]) -> List[str]:
    """Normalize a list of skills and deduplicate.
    
    Args:
        skills: List of raw skill strings
        
    Returns:
        Deduplicated list of canonical skill names
    """
    seen = set()
    normalized = []
    
    for skill in skills:
        canonical = normalize_skill(skill)
        canonical_lower = canonical.lower()
        if canonical_lower not in seen:
            seen.add(canonical_lower)
            normalized.append(canonical)
    
    return normalized


def extract_skills_from_text(text: str) -> List[str]:
    """Extract skill names from free-form text.
    
    Uses multiple strategies:
    1. Match known canonical skills/aliases in the text
    2. Extract comma/pipe-separated lists
    3. Match common tech patterns
    
    Args:
        text: Free-form text (e.g., skills section, experience description)
        
    Returns:
        List of extracted skill names (not yet normalized)
    """
    if not text:
        return []
    
    found_skills = []
    text_lower = text.lower()
    
    # Strategy 1: Match known aliases in text
    for alias, canonical in SKILL_ALIASES.items():
        # Use word boundary matching for short aliases to avoid false positives
        if len(alias) <= 2:
            pattern = r'\b' + re.escape(alias) + r'\b'
            if re.search(pattern, text_lower):
                if canonical not in found_skills:
                    found_skills.append(canonical)
        else:
            if alias in text_lower:
                if canonical not in found_skills:
                    found_skills.append(canonical)
    
    # Strategy 2: Extract from comma/pipe-separated lists
    list_patterns = re.findall(
        r'(?:^|\n)([^\n]*(?:[,|;])[^\n]*)',
        text
    )
    for match in list_patterns:
        items = re.split(r'[,|;]', match)
        for item in items:
            cleaned = item.strip().strip('•-→▪●* ')
            if 2 <= len(cleaned) <= 40:
                normalized = normalize_skill(cleaned)
                if normalized not in found_skills:
                    found_skills.append(normalized)
    
    return found_skills
