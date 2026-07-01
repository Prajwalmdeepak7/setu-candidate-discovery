# =============================================================================
# Setu — Sample Resume Data Generator
# =============================================================================
# Generates synthetic Indian-style resumes for demo/testing purposes.
# These resumes simulate real-world diversity: varied formats, skill naming
# conventions, date formats, and even some Hindi/code-mixed content.
# =============================================================================

import os
import json
from typing import List, Dict

# Directory where sample resumes are stored as text files
SAMPLE_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "data", "raw", "sample_resumes")


def get_sample_resumes() -> List[Dict[str, str]]:
    """Return a list of synthetic Indian-style resume dicts for demo.
    
    Each dict has 'filename' and 'content' keys. These simulate the
    text extracted from real PDF/DOCX resumes and cover a range of:
    - Experience levels (fresher to 10+ years)
    - Skill naming variations (ReactJS vs React.js)
    - Date format inconsistencies (DD/MM/YYYY, Mon'YY, bare years)
    - Indian degree formats (B.Tech, B.E., BCA)
    - Code-mixed content (some Hindi mixed in)
    """
    
    resumes = [
        {
            "filename": "resume_ananya_sharma.txt",
            "content": """ANANYA SHARMA
Email: ananya.sharma@gmail.com | Phone: +91-9876543210
LinkedIn: linkedin.com/in/ananyasharma | Location: Bangalore, Karnataka

CAREER OBJECTIVE
Passionate full-stack developer with 5+ years of experience in building scalable web applications.
Seeking a challenging role where I can leverage my expertise in React and Node.js.

TECHNICAL SKILLS
Programming Languages: Python, JavaScript, TypeScript, Java
Frontend: ReactJS, Redux, Next.js, HTML5, CSS3, Tailwind CSS
Backend: Node.js, Express.js, Django, FastAPI
Databases: PostgreSQL, MongoDB, Redis
Cloud & DevOps: AWS (EC2, S3, Lambda), Docker, Kubernetes, Jenkins, GitHub Actions
Tools: Git, JIRA, Figma, Postman, VS Code

WORK EXPERIENCE

Senior Software Engineer | Flipkart | Jun 2022 - Present
- Led a team of 4 developers to build the seller onboarding microservice using React and Node.js
- Reduced API response time by 40% through Redis caching and query optimization
- Implemented CI/CD pipeline using Jenkins and Docker, reducing deployment time by 60%
- Mentored 2 junior developers and conducted code reviews

Software Engineer | Infosys | Jul 2019 - May 2022
- Developed RESTful APIs using Django and PostgreSQL for enterprise clients
- Built responsive UI components using React.js and Redux
- Worked on migrating monolithic application to microservices architecture
- Participated in Agile/Scrum ceremonies and sprint planning

Intern | TCS | Jan 2019 - Jun 2019
- Developed a student management dashboard using Python Flask and MySQL
- Wrote unit tests achieving 85% code coverage

EDUCATION
B.Tech in Computer Science | IIT Bangalore | 2019
CGPA: 8.7/10

PROJECTS
E-Commerce Platform (Personal Project)
- Built a full-stack e-commerce app using React, Node.js, and MongoDB
- Integrated Razorpay payment gateway and implemented JWT authentication
- Deployed on AWS using Docker containers and Kubernetes

Open Source Contribution - React Native Navigation Library
- Contributed bug fixes and performance improvements
- 200+ GitHub stars on the project

CERTIFICATIONS
- AWS Certified Solutions Architect - Associate (2023)
- Google Cloud Professional Data Engineer (2022)
"""
        },
        {
            "filename": "resume_rajesh_kumar.txt",
            "content": """RAJESH KUMAR
Personal Details:
Email ID: rajesh.k.dev@yahoo.co.in
Contact No.: 09123456789
Address: Hyderabad, Telangana

Profile Summary
Results-oriented Data Scientist with 3 years of hands-on experience in Machine Learning,
Deep Learning, and Natural Language Processing. Strong background in statistical analysis
and data visualization.

Areas of Expertise
Machine Learning | Deep Learning | NLP | Python | TensorFlow | PyTorch | Scikit-learn |
Pandas | NumPy | SQL | Power BI | Tableau | Apache Spark | AWS SageMaker | MLflow

Professional Experience

Data Scientist, Wipro Technologies, Hyderabad
August 2021 to Till Date
- Developed recommendation engine using collaborative filtering, increasing user engagement by 25%
- Built NLP pipeline for sentiment analysis of customer reviews using BERT and transformers
- Created automated ML pipeline using MLflow for model versioning and deployment
- Performed A/B testing and statistical analysis for product feature evaluation
- Mera kaam mainly Python aur TensorFlow mein hota hai (My work is mainly in Python and TensorFlow)

Junior Data Analyst, Tech Mahindra, Pune
2019 - 2021
- Analyzed large datasets using Python and SQL to derive business insights
- Created interactive dashboards in Power BI and Tableau
- Automated weekly reporting process, saving 10 hours per week
- Applied regression and classification models for customer churn prediction

Educational Qualifications
Master of Science (M.Sc.) in Data Science - IIIT Hyderabad - 2019 - 8.2 CGPA
Bachelor of Technology (B.Tech) in Information Technology - JNTU Hyderabad - 2017 - 7.5 CGPA

Certifications & Awards
- IBM Data Science Professional Certificate
- Best Employee Award, Wipro (Q2 2023)
- Published paper on NLP in Indian Languages at ICON 2022 conference

Major Projects
Customer Churn Prediction Model
- Built end-to-end ML pipeline using XGBoost and SHAP for explainability
- Achieved 92% accuracy on test dataset
- Technologies: Python, Scikit-learn, XGBoost, SHAP, Flask

Hindi Sentiment Analysis Tool
- Developed multilingual sentiment classifier for Hindi and Hinglish text
- Used fine-tuned multilingual BERT model
- Technologies: PyTorch, Transformers, FastAPI
"""
        },
        {
            "filename": "resume_priya_patel.txt",
            "content": """Priya Patel
priya.patel2023@gmail.com | 8765432109 | Ahmedabad, Gujarat
GitHub: github.com/priyapatel | LinkedIn: linkedin.com/in/priyapatel

ABOUT ME
Creative UI/UX Designer and Frontend Developer with a passion for building beautiful,
accessible, and user-friendly digital experiences. 2 years of professional experience.

KEY SKILLS
* Figma, Adobe XD, Sketch, InVision
* HTML5, CSS3, JavaScript, React.js
* User Research & Wireframing
* Responsive Web Design
* Accessibility (WCAG 2.1)
* Design Systems & Component Libraries

EMPLOYMENT HISTORY

UI/UX Developer — Zeta (Fintech), Ahmedabad
March 2023 - Present
→ Designed and developed the company's design system with 50+ reusable React components
→ Conducted user research interviews with 100+ users to improve onboarding flow
→ Reduced bounce rate by 35% through UX improvements on landing pages
→ Collaborated with product and engineering teams in an Agile environment

Frontend Developer Trainee — Crest Data Systems, Ahmedabad
Jan'22 - Feb'23
→ Built responsive web pages using HTML, CSS, and vanilla JavaScript
→ Converted Figma designs to pixel-perfect React components
→ Learned and applied accessibility best practices (WCAG 2.1 AA compliance)

EDUCATION
B.E. (Computer Engineering) - Gujarat Technological University - 2021
Percentage: 78%

Diploma in Multimedia & Web Design - NIFT, Ahmedabad - 2018

PORTFOLIO PROJECTS
1. FinDash - Financial Dashboard UI
   - Modern fintech dashboard with dark mode, real-time charts
   - Tech: React, D3.js, Styled Components
   - Live: findash.priyapatel.dev

2. AccessiKit - Accessibility Testing Chrome Extension
   - Chrome extension for automated WCAG compliance checking
   - Tech: JavaScript, Chrome Extensions API
   - 500+ users on Chrome Web Store

CERTIFICATIONS
- Google UX Design Certificate (Coursera, 2022)
- Meta Front-End Developer Professional Certificate (2023)
"""
        },
        {
            "filename": "resume_amit_verma.txt",
            "content": """AMIT VERMA
Contact Information
Phone: +91 70009 12345
Email: amit.verma.sde@outlook.com
Location: Noida, Uttar Pradesh

PROFESSIONAL SUMMARY
Experienced Backend Engineer specializing in Java/Spring Boot ecosystem with 8 years of
experience building high-performance distributed systems. Strong expertise in microservices
architecture, system design, and cloud-native applications.

TECHNICAL PROFICIENCIES
Languages: Java, Kotlin, Python, Go
Frameworks: Spring Boot, Spring Cloud, Hibernate, gRPC
Databases: Oracle, PostgreSQL, MySQL, Cassandra, Redis, Elasticsearch
Message Queues: Apache Kafka, RabbitMQ
Cloud: Amazon Web Services (EC2, ECS, RDS, SQS, SNS, CloudFormation)
DevOps: Docker, K8s, Terraform, Ansible, Jenkins, ArgoCD
Monitoring: Prometheus, Grafana, ELK Stack, Datadog

EXPERIENCE

Lead Software Engineer — Amazon, Bangalore
04/2021 - Present
- Architected and led development of order management system handling 1M+ orders/day
- Designed event-driven microservices using Kafka and Spring Cloud
- Reduced system latency by 60% through caching strategies and database optimization
- Managed team of 6 engineers, conducted architecture reviews and technical interviews
- Implemented observability stack with Prometheus, Grafana, and distributed tracing

Senior Software Engineer — PayTM, Noida
2018 - 2021
- Built payment processing microservices handling 500K transactions/day
- Implemented distributed caching with Redis Cluster
- Designed and implemented API gateway using Spring Cloud Gateway
- Led migration from monolith to microservices, reducing deployment cycles from weeks to days
- 99.99% uptime achieved through circuit breaker patterns and graceful degradation

Software Engineer — HCL Technologies, Noida
July 2016 to March 2018
- Developed enterprise Java applications using Spring MVC and Hibernate
- Implemented RESTful web services for banking domain clients
- Performed code reviews and mentored junior developers

EDUCATION
Bachelor of Technology (B.Tech) in Computer Science & Engineering
NIT Allahabad | 2016 | CGPA: 8.1/10

CERTIFICATIONS
- AWS Certified Solutions Architect - Professional
- Oracle Certified Professional, Java SE 11 Developer
- Certified Kubernetes Administrator (CKA)

KEY PROJECTS AT WORK
Order Routing Optimization System (Amazon)
- Real-time order routing across 100+ fulfillment centers
- Used graph algorithms and ML-based demand prediction
- Technologies: Java, Spring Boot, Kafka, DynamoDB, SageMaker

Payment Fraud Detection Pipeline (PayTM)
- Real-time fraud detection processing 10K transactions/second
- Implemented streaming pipeline with Kafka Streams
- Technologies: Java, Kafka Streams, Redis, Elasticsearch
"""
        },
        {
            "filename": "resume_sneha_reddy.txt",
            "content": """SNEHA REDDY
sneha.reddy@gmail.com
+91-9988776655
Bangalore, India

Career Summary
DevOps Engineer with 4 years of experience in CI/CD, cloud infrastructure, and container
orchestration. Passionate about infrastructure automation and site reliability engineering.

IT Skills
Cloud Platforms: AWS, Google Cloud Platform (GCP)
Containers: Docker, Kubernetes, Helm, Istio
IaC: Terraform, CloudFormation, Pulumi
CI/CD: Jenkins, GitLab CI, GitHub Actions, ArgoCD
Monitoring: Prometheus, Grafana, PagerDuty, New Relic
Scripting: Bash, Python, Go
OS: Linux (Ubuntu, CentOS, Amazon Linux)
Version Control: Git, GitHub, GitLab

Work History

DevOps Engineer - Razorpay, Bangalore
Jun 2022 - Present
• Managed Kubernetes clusters (EKS) running 200+ microservices in production
• Implemented GitOps workflow using ArgoCD, reducing deployment errors by 80%
• Built infrastructure-as-code using Terraform for multi-region AWS setup
• Designed and implemented centralized logging with ELK Stack
• On-call rotation for production incidents, maintained 99.95% SLA

Cloud Engineer - Mindtree, Bangalore
2020 - 2022
• Provisioned and managed AWS infrastructure for enterprise clients
• Automated server provisioning using Ansible and Terraform
• Set up CI/CD pipelines using Jenkins and GitLab CI
• Implemented monitoring and alerting using Prometheus and Grafana

EDUCATION
B.Tech - Computer Science - PES University, Bangalore - 2020
CGPA: 8.5

PROJECTS
Kubernetes Auto-Scaler Plugin
- Custom HPA plugin for cost-optimized pod scaling based on business metrics
- Technologies: Go, Kubernetes API, Prometheus

Infrastructure Cost Optimizer
- Tool to analyze and optimize AWS spending across multiple accounts
- Reduced infrastructure costs by 30%
- Technologies: Python, Boto3, React (dashboard)

Certifications
- AWS Certified DevOps Engineer - Professional
- Certified Kubernetes Administrator (CKA)
- HashiCorp Certified Terraform Associate
"""
        },
        {
            "filename": "resume_vikram_singh.txt",
            "content": """विक्रम सिंह (Vikram Singh)
Email: vikram.singh@gmail.com
Mobile: 9876501234
Location: Delhi NCR

Career Objective
Mujhe ek aisi company mein kaam karna hai jahan mera technical knowledge aur experience
ka sahi upyog ho sake. (I want to work in a company where my technical knowledge and 
experience can be properly utilized.)

5 saal ka experience hai software development mein, mainly Java aur Android mein.
(5 years of experience in software development, mainly in Java and Android.)

Technical Skills
Programming: Java, Kotlin, Python, C++
Mobile Development: Android SDK, Jetpack Compose, Flutter, React Native
Backend: Spring Boot, Node.js
Database: SQLite, Room DB, Firebase, MySQL, PostgreSQL
Tools: Android Studio, Git, JIRA, Firebase, Google Play Console
API Integration: REST APIs, GraphQL, Retrofit, OkHttp
Testing: JUnit, Espresso, Mockito

Work Experience

Senior Android Developer | MakeMyTrip | Delhi
January 2022 - Present
- Lead Android developer for the hotel booking module (10M+ downloads app)
- Migrated legacy Java codebase to Kotlin with Jetpack Compose UI
- Implemented offline-first architecture using Room DB and WorkManager
- Reduced app crash rate from 2.5% to 0.3% through systematic bug fixing
- Integrated Google Maps and location services for nearby hotel search

Android Developer | Paytm | Noida
2020 - 2021
- Developed UPI payment flow in the Paytm Android app
- Implemented biometric authentication (fingerprint, face unlock)
- Built custom UI components following Material Design guidelines
- App performance optimization - reduced cold start time by 40%

Software Developer | Cognizant | Gurgaon
Jul 2018 - Dec 2019
- Developed enterprise Android applications for banking clients
- Built RESTful API integration layer using Retrofit and RxJava
- Participated in code reviews and Agile development process

Education
Bachelor of Technology (B.Tech) - Computer Science
DTU (Delhi Technological University) - 2018
Percentage: 75%

Projects
TravelBuddy - Trip Planning App
- Social travel planning app with itinerary sharing and expense splitting
- Tech: Kotlin, Jetpack Compose, Firebase, Google Maps API
- 50K+ downloads on Google Play Store

SmartGrocery - Grocery Delivery App (Freelance)
- Full grocery delivery platform with real-time order tracking
- Tech: Flutter, Firebase, Razorpay, Google Maps
"""
        },
        {
            "filename": "resume_meera_iyer.txt",
            "content": """MEERA IYER
meera.iyer@protonmail.com | +91 9445566778 | Chennai, Tamil Nadu
LinkedIn: linkedin.com/in/meeraiyer

Profile Summary
Product Manager with 6 years of experience spanning product strategy, data analytics, and
cross-functional team leadership. Background in engineering with MBA from IIM Calcutta.
Passionate about building products that solve real problems for Indian consumers.

Core Competencies
Product Strategy | Roadmap Planning | Data Analytics | A/B Testing | User Research |
Stakeholder Management | Agile/Scrum | SQL | Python | Tableau | JIRA | Confluence |
Growth Hacking | Funnel Optimization | Product-Market Fit | OKRs & KPIs

Professional Experience

Senior Product Manager — Swiggy, Bangalore
Apr 2022 - Present
• Own the Swiggy Instamart product vertical (quick commerce)
• Led launch of 15-minute delivery feature, growing MAU by 45%
• Defined product roadmap and prioritized features using RICE framework
• Collaborated with engineering, design, operations, and marketing teams
• Managed P&L for the Instamart category with ₹500Cr+ annual GMV

Product Manager — Freshworks, Chennai
2020 - 2022
• Managed Freshdesk ticketing product for SMB segment
• Conducted 50+ customer discovery interviews to identify pain points
• Shipped 12 features in 18 months, increasing NPS from 35 to 52
• Analyzed product metrics using SQL, Python, and Mixpanel

Business Analyst — Mu Sigma, Bangalore
2017 - 2019
• Delivered analytics solutions for Fortune 500 clients
• Built predictive models using Python and R
• Created executive dashboards in Tableau and Power BI

Education
MBA (Product Management) - IIM Calcutta - 2020 - CGPA: 7.8
B.Tech (Electronics & Communication) - Anna University, Chennai - 2017 - CGPA: 8.3

Key Projects
Instamart Dark Store Optimization
- Built demand forecasting model to optimize inventory across 200+ dark stores
- Reduced wastage by 20% and stockouts by 35%
- Used: Python, XGBoost, Time Series Analysis

Customer Segmentation Engine (Freshworks)
- Developed RFM-based customer segmentation for targeted campaigns
- Increased email open rates by 40% through personalized messaging
- Used: SQL, Python, Mixpanel

Certifications
- Product Management Certificate - Product School (2021)
- Google Analytics Certified
- Certified Scrum Product Owner (CSPO)
"""
        },
        {
            "filename": "resume_arjun_nair.txt",
            "content": """ARJUN NAIR
arjun.nair@gmail.com
Ph: +91-8899001122
Kochi, Kerala

OBJECTIVE
Fresh B.Tech graduate seeking entry-level software development position.
Eager to learn and grow in a dynamic tech environment.

SKILLS
C, C++, Java, Python, JavaScript
HTML, CSS, React.js
MySQL, MongoDB
Git, Linux
Data Structures & Algorithms
Object-Oriented Programming

EDUCATION
B.Tech Computer Science & Engineering
College of Engineering Trivandrum (CET) - 2024
CGPA: 7.9/10

Higher Secondary (12th) - Kerala State Board - 2020
Percentage: 95%

INTERNSHIP
Software Development Intern — UST Global, Trivandrum
May 2023 - August 2023
- Developed REST APIs using Java Spring Boot
- Built frontend components using React.js
- Learned Agile methodology and participated in daily standups
- Final project: Employee management system

ACADEMIC PROJECTS
1. College Event Management System
   - Web application for managing college events, registrations, and attendance
   - Technologies: React.js, Node.js, MongoDB, Express.js
   
2. Plant Disease Detection using CNN
   - Deep learning model to detect plant diseases from leaf images
   - Achieved 94% accuracy on test dataset
   - Technologies: Python, TensorFlow, OpenCV, Flask

3. Chat Application with End-to-End Encryption
   - Real-time chat app with E2E encryption using Signal protocol
   - Technologies: Java, WebSocket, React Native

ACHIEVEMENTS
- Won 1st place at IEEE Hackathon, CET 2023
- Published paper on ML-based plant disease detection at ICCCNT 2023
- Open source contributor - contributed to Apache Kafka documentation
- GDG (Google Developer Group) campus lead, CET chapter

EXTRA-CURRICULAR
- Technical blog writer on Medium (1K+ followers)
- Volunteer at Kerala Startup Mission events
"""
        },
    ]
    
    return resumes


def get_sample_job_description() -> str:
    """Return a sample job description for demo/testing.
    
    This JD represents a typical Indian tech company mid-senior level
    full-stack developer role with specific skill requirements.
    """
    return """
SENIOR FULL-STACK DEVELOPER
Company: TechNova Solutions Pvt. Ltd.
Location: Bangalore, Karnataka (Hybrid - 3 days in office)
Experience: 4-8 years

About the Role:
We are looking for a Senior Full-Stack Developer to join our product engineering team.
You will be responsible for building and scaling our SaaS platform serving 500+ enterprise
clients across India and Southeast Asia. This role requires strong technical skills,
leadership ability, and experience with modern cloud-native architectures.

Must-Have Skills:
- React.js / Next.js (advanced proficiency)
- Node.js / Python (backend development)
- PostgreSQL or similar relational database
- RESTful API design and implementation
- Docker and container orchestration (Kubernetes preferred)
- Git version control and CI/CD practices
- Strong understanding of data structures and algorithms

Nice-to-Have Skills:
- TypeScript
- GraphQL
- Redis / Message Queues (Kafka, RabbitMQ)
- AWS or GCP cloud services
- Microservices architecture
- System design experience
- Agile/Scrum methodology

Responsibilities:
- Design, develop, and maintain scalable web applications
- Lead technical architecture decisions for new features
- Mentor junior developers and conduct code reviews
- Collaborate with product managers, designers, and QA engineers
- Write clean, well-tested, and documented code
- Participate in on-call rotation for production support
- Drive performance optimization and technical debt reduction

Domain Context:
Enterprise SaaS platform for HR tech / workforce management. The platform handles
employee onboarding, payroll processing, attendance management, and performance
reviews for large enterprises. Understanding of HR domain or B2B SaaS is a plus.

Required Education:
B.Tech / B.E. in Computer Science or related field. M.Tech preferred but not mandatory.

Compensation: ₹25-45 LPA (based on experience)
"""


def save_sample_resumes(output_dir: str = None) -> List[str]:
    """Save sample resumes as text files to the specified directory.
    
    Args:
        output_dir: Directory to save resumes. Defaults to data/raw/sample_resumes/
        
    Returns:
        List of file paths of saved resumes
    """
    if output_dir is None:
        output_dir = SAMPLE_DIR
    
    os.makedirs(output_dir, exist_ok=True)
    
    saved_paths = []
    for resume in get_sample_resumes():
        file_path = os.path.join(output_dir, resume["filename"])
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(resume["content"])
        saved_paths.append(file_path)
    
    # Also save the sample JD
    jd_path = os.path.join(output_dir, "..", "sample_jd.txt")
    with open(jd_path, "w", encoding="utf-8") as f:
        f.write(get_sample_job_description())
    saved_paths.append(jd_path)
    
    return saved_paths


if __name__ == "__main__":
    paths = save_sample_resumes()
    print(f"Saved {len(paths)} sample files:")
    for p in paths:
        print(f"  {p}")
