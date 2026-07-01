# =============================================================================
# Setu — Skill Proximity Graph
# =============================================================================
# KEY DIFFERENTIATOR: Unlike hard exact-match ATS systems, Setu's skill
# graph gives PARTIAL CREDIT for related-but-non-identical skills.
# 
# Example: JD requires "React" → candidate has "Next.js" → partial credit
# because Next.js is built on React (proximity ~0.75).
#
# In lightweight mode: uses pre-computed similarity based on known skill
# relationships (no model download required).
# In full mode: computes embeddings via bge-m3 for all skills and builds
# the graph from cosine similarities.
# =============================================================================

import logging
from typing import Dict, List, Tuple, Optional

logger = logging.getLogger(__name__)

# Pre-computed skill proximity graph for lightweight mode
# Values represent semantic similarity [0, 1] between skill pairs
# Curated based on real-world skill relatedness in Indian tech roles
PRECOMPUTED_PROXIMITIES: Dict[str, Dict[str, float]] = {
    # Frontend
    "React": {
        "Next.js": 0.78, "Vue.js": 0.65, "Angular": 0.62, "JavaScript": 0.75,
        "TypeScript": 0.68, "Redux": 0.72, "HTML": 0.55, "CSS": 0.50,
        "React Native": 0.80, "Tailwind CSS": 0.45, "jQuery": 0.40,
        "Frontend Development": 0.82, "Material UI": 0.60, "D3.js": 0.42,
        "Styled Components": 0.55, "Webpack": 0.48,
    },
    "Next.js": {
        "React": 0.78, "Vue.js": 0.55, "JavaScript": 0.70, "TypeScript": 0.72,
        "Node.js": 0.65, "Frontend Development": 0.78,
    },
    "Vue.js": {
        "React": 0.65, "Angular": 0.63, "JavaScript": 0.72, "Next.js": 0.55,
        "Frontend Development": 0.80,
    },
    "Angular": {
        "React": 0.62, "Vue.js": 0.63, "TypeScript": 0.72, "JavaScript": 0.68,
        "Frontend Development": 0.78, "RxJS": 0.70,
    },
    
    # Backend
    "Node.js": {
        "Express.js": 0.82, "JavaScript": 0.78, "TypeScript": 0.70,
        "NestJS": 0.75, "Backend Development": 0.80, "REST API": 0.65,
        "Next.js": 0.65, "Python": 0.40,
    },
    "Python": {
        "Django": 0.72, "Flask": 0.70, "FastAPI": 0.68, "Machine Learning": 0.58,
        "Data Science": 0.55, "Pandas": 0.62, "NumPy": 0.60, "Scikit-learn": 0.58,
        "Backend Development": 0.65, "REST API": 0.55,
    },
    "Django": {
        "Python": 0.72, "Flask": 0.68, "FastAPI": 0.65, "REST API": 0.70,
        "Django REST Framework": 0.90, "Backend Development": 0.80, "PostgreSQL": 0.55,
    },
    "Flask": {
        "Python": 0.70, "Django": 0.68, "FastAPI": 0.72, "REST API": 0.68,
        "Backend Development": 0.75,
    },
    "FastAPI": {
        "Python": 0.68, "Flask": 0.72, "Django": 0.65, "REST API": 0.75,
        "Backend Development": 0.78,
    },
    "Java": {
        "Spring Boot": 0.78, "Spring": 0.80, "Hibernate": 0.72, "Kotlin": 0.65,
        "Maven": 0.58, "Gradle": 0.58, "JUnit": 0.55, "Android": 0.55,
        "Backend Development": 0.70, "Microservices": 0.55,
    },
    "Spring Boot": {
        "Java": 0.78, "Spring": 0.90, "Hibernate": 0.70, "Microservices": 0.68,
        "REST API": 0.72, "Backend Development": 0.82,
    },
    
    # AI/ML
    "Machine Learning": {
        "Deep Learning": 0.88, "Data Science": 0.82, "Artificial Intelligence": 0.90,
        "NLP": 0.72, "Computer Vision": 0.70, "TensorFlow": 0.68,
        "PyTorch": 0.68, "Scikit-learn": 0.75, "Python": 0.58,
    },
    "Deep Learning": {
        "Machine Learning": 0.88, "TensorFlow": 0.78, "PyTorch": 0.80,
        "NLP": 0.72, "Computer Vision": 0.75, "Keras": 0.75,
        "Artificial Intelligence": 0.85, "Neural Networks": 0.90,
    },
    "TensorFlow": {
        "PyTorch": 0.75, "Keras": 0.85, "Deep Learning": 0.78,
        "Machine Learning": 0.68, "Python": 0.55,
    },
    "PyTorch": {
        "TensorFlow": 0.75, "Deep Learning": 0.80, "Machine Learning": 0.68,
        "Python": 0.55, "Keras": 0.65,
    },
    "NLP": {
        "Machine Learning": 0.72, "Deep Learning": 0.72, "Transformers": 0.80,
        "Hugging Face": 0.75, "LLM": 0.82, "Python": 0.50,
        "Generative AI": 0.72,
    },
    
    # Cloud & DevOps
    "AWS": {
        "GCP": 0.78, "Azure": 0.80, "Cloud Computing": 0.88,
        "Docker": 0.55, "Kubernetes": 0.55, "Terraform": 0.58,
        "AWS EC2": 0.85, "AWS S3": 0.82, "AWS Lambda": 0.80,
    },
    "GCP": {
        "AWS": 0.78, "Azure": 0.78, "Cloud Computing": 0.88,
        "Docker": 0.52, "Kubernetes": 0.58,
    },
    "Azure": {
        "AWS": 0.80, "GCP": 0.78, "Cloud Computing": 0.88,
    },
    "Docker": {
        "Kubernetes": 0.82, "DevOps": 0.78, "CI/CD": 0.65,
        "Container": 0.90, "Docker Compose": 0.88,
        "Helm": 0.65, "Terraform": 0.55,
    },
    "Kubernetes": {
        "Docker": 0.82, "DevOps": 0.80, "Helm": 0.78, "Istio": 0.72,
        "CI/CD": 0.62, "Cloud Computing": 0.65, "Container": 0.85,
    },
    "Terraform": {
        "Ansible": 0.72, "DevOps": 0.75, "AWS": 0.58, "Docker": 0.55,
        "Infrastructure as Code": 0.90, "Cloud Computing": 0.60,
    },
    "Jenkins": {
        "CI/CD": 0.85, "GitLab CI": 0.80, "GitHub Actions": 0.78,
        "DevOps": 0.72, "ArgoCD": 0.65,
    },
    
    # Databases
    "PostgreSQL": {
        "MySQL": 0.85, "SQL": 0.88, "Oracle DB": 0.78, "SQLite": 0.72,
        "Database": 0.90, "DynamoDB": 0.55,
    },
    "MongoDB": {
        "Redis": 0.58, "Cassandra": 0.65, "DynamoDB": 0.62,
        "Elasticsearch": 0.55, "Database": 0.80, "NoSQL": 0.85,
    },
    "SQL": {
        "PostgreSQL": 0.88, "MySQL": 0.88, "Oracle DB": 0.82, "SQLite": 0.78,
        "Database": 0.90,
    },
    "Redis": {
        "MongoDB": 0.58, "Elasticsearch": 0.55, "Caching": 0.85,
        "Database": 0.65,
    },
    "Apache Kafka": {
        "RabbitMQ": 0.75, "Message Queue": 0.88, "Event Streaming": 0.90,
        "Microservices": 0.60,
    },
    
    # Mobile
    "Android": {
        "Kotlin": 0.78, "Java": 0.55, "Flutter": 0.55,
        "React Native": 0.52, "Jetpack Compose": 0.80,
        "Mobile Development": 0.88,
    },
    "iOS": {
        "Swift": 0.82, "SwiftUI": 0.80, "Objective-C": 0.65,
        "React Native": 0.52, "Flutter": 0.55,
        "Mobile Development": 0.88,
    },
    "Flutter": {
        "Dart": 0.85, "React Native": 0.72, "Android": 0.55, "iOS": 0.55,
        "Mobile Development": 0.85,
    },
    
    # Data & Analytics
    "Data Science": {
        "Machine Learning": 0.82, "Python": 0.55, "Pandas": 0.72,
        "Data Analytics": 0.85, "Tableau": 0.58, "Power BI": 0.55,
        "Statistics": 0.78,
    },
    "Tableau": {
        "Power BI": 0.82, "Data Analytics": 0.75, "Data Visualization": 0.88,
        "Looker": 0.72,
    },
    
    # Methodologies
    "Agile": {
        "Scrum": 0.85, "Kanban": 0.72, "JIRA": 0.62,
    },
    "Microservices": {
        "Docker": 0.65, "Kubernetes": 0.60, "REST API": 0.62,
        "Spring Boot": 0.68, "System Design": 0.65, "Apache Kafka": 0.60,
    },
    "System Design": {
        "Microservices": 0.65, "Design Patterns": 0.72, "Architecture": 0.82,
    },
}


def build_skill_graph(
    skills: List[str], 
    model=None, 
    lightweight: bool = True
) -> Dict[str, Dict[str, float]]:
    """Build a skill proximity graph.
    
    In lightweight mode (default): uses pre-computed similarity dictionary.
    In full mode: computes embeddings and cosine similarity for all skill pairs.
    
    Args:
        skills: List of skill names to include in the graph
        model: Encoder model instance (for full mode)
        lightweight: If True, use pre-computed graph
        
    Returns:
        Nested dict: {skill: {related_skill: similarity_score}}
    """
    if lightweight or model is None:
        logger.info(f"Building skill graph in lightweight mode "
                    f"({len(PRECOMPUTED_PROXIMITIES)} base skills)")
        return PRECOMPUTED_PROXIMITIES
    
    # Full mode: compute embeddings for all skills
    try:
        import numpy as np
        
        all_skills = list(set(skills) | set(PRECOMPUTED_PROXIMITIES.keys()))
        embeddings = model.encode(all_skills)
        
        # Normalize
        norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
        norms[norms == 0] = 1
        embeddings = embeddings / norms
        
        # Compute cosine similarity matrix
        sim_matrix = np.dot(embeddings, embeddings.T)
        
        # Build graph
        graph: Dict[str, Dict[str, float]] = {}
        for i, skill_i in enumerate(all_skills):
            graph[skill_i] = {}
            for j, skill_j in enumerate(all_skills):
                if i != j and sim_matrix[i][j] > 0.4:
                    graph[skill_i][skill_j] = float(sim_matrix[i][j])
        
        # Merge with precomputed (precomputed takes precedence for known pairs)
        for skill, related in PRECOMPUTED_PROXIMITIES.items():
            if skill not in graph:
                graph[skill] = {}
            graph[skill].update(related)
        
        logger.info(f"Built full skill graph with {len(graph)} skills")
        return graph
        
    except Exception as e:
        logger.warning(f"Full graph build failed ({e}), falling back to precomputed")
        return PRECOMPUTED_PROXIMITIES


def get_skill_proximity(
    skill1: str, 
    skill2: str, 
    graph: Dict[str, Dict[str, float]]
) -> float:
    """Get proximity score between two skills.
    
    Checks both directions (skill1→skill2 and skill2→skill1) since
    the graph may not be perfectly symmetric.
    
    Args:
        skill1: First skill name
        skill2: Second skill name
        graph: Skill proximity graph
        
    Returns:
        Similarity score [0, 1], or 0.0 if no relationship found
    """
    # Exact match
    if skill1.lower() == skill2.lower():
        return 1.0
    
    # Direct lookup
    score = graph.get(skill1, {}).get(skill2, 0.0)
    if score > 0:
        return score
    
    # Reverse lookup
    score = graph.get(skill2, {}).get(skill1, 0.0)
    return score


def get_related_skills(
    skill: str, 
    graph: Dict[str, Dict[str, float]], 
    top_k: int = 10
) -> List[Tuple[str, float]]:
    """Get the top-K most related skills for a given skill.
    
    Args:
        skill: Skill name to look up
        graph: Skill proximity graph
        top_k: Maximum number of related skills to return
        
    Returns:
        List of (skill_name, similarity_score) tuples, sorted by score desc
    """
    related = graph.get(skill, {})
    
    if not related:
        return []
    
    sorted_related = sorted(related.items(), key=lambda x: x[1], reverse=True)
    return sorted_related[:top_k]
