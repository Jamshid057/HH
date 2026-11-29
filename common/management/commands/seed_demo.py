import base64
import os
import random
import secrets
from datetime import timedelta

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from accounts.models import CustomUser
from candidates.models import CandidateProfile
from common.models import Country, Education, JobRole, Post
from companies.models import Company
from jobs.models import Job
from socials.models import Social

PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
)

ROLES = [
    "Graphics & Design",
    "Code & Programming",
    "Digital Marketing",
    "Video & Animation",
    "Music & Audio",
    "Account & Finance",
    "Health & Care",
    "Data & Science",
]
EDU = ["High School", "Bachelor's Degree", "Master's Degree", "PhD"]
COUNTRIES = ["Uzbekistan", "Kazakhstan", "Turkey", "Germany", "United States"]
SOCIALS = ["Facebook", "Twitter", "Instagram", "LinkedIn", "Telegram", "YouTube"]
COMPANIES = [
    "Dribbble",
    "Upwork",
    "Slack",
    "Freepik",
    "Figma",
    "Notion",
    "Uzum",
    "Click",
]
TITLES = [
    "Senior UX Designer",
    "Frontend Developer",
    "Backend Engineer (Django)",
    "Marketing Manager",
    "Product Designer",
    "Data Analyst",
    "QA Engineer",
    "Technical Support",
    "Motion Designer",
    "Accountant",
    "DevOps Engineer",
    "Content Writer",
]
POSTS = [
    ("20 cool fonts for web and graphic design", "Design"),
    ("How to write a CV that gets interviews", "Career"),
    ("Remote work: pros and cons", "Lifestyle"),
    ("Salary negotiation 101", "Career"),
    ("Hiring in 2026: what employers want", "Business"),
    ("Portfolio tips for junior developers", "Programming"),
]
EXPERIENCE = ["0-1", "1-2", "2-3", "3-5", "5+"]
LOREM = (
    "Lorem ipsum dolor sit amet, consectetur adipiscing elit. "
    "Praesent non sem facilisis, hendrerit nisi vitae, volutpat quam.\n\n"
)


class Command(BaseCommand):
    help = "Fill the database with demo data (development only)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--password",
            default=os.environ.get("DEMO_PASSWORD"),
            help="Demo account password (default: $DEMO_PASSWORD, else random).",
        )
        parser.add_argument(
            "--domain", default="demo.uz", help="Email domain for demo accounts."
        )
        parser.add_argument("--candidates", type=int, default=6)
        parser.add_argument(
            "--seed", type=int, default=42, help="Random seed for repeatable data."
        )
        parser.add_argument(
            "--force", action="store_true", help="Allow running when DEBUG is False."
        )

    def handle(self, *args, **opts):
        if not settings.DEBUG and not opts["force"]:
            raise CommandError(
                "Refusing to seed demo data while DEBUG is False (use --force)."
            )

        self.rng = random.Random(opts["seed"])
        self.domain = opts["domain"]
        self.password = opts["password"] or secrets.token_urlsafe(12)
        pick = self.rng.choice

        roles = [JobRole.objects.get_or_create(name=n)[0] for n in ROLES]
        edus = [Education.objects.get_or_create(name=n)[0] for n in EDU]
        countries = [Country.objects.get_or_create(name=n)[0] for n in COUNTRIES]

        for n in SOCIALS:
            if not Social.objects.filter(name=n).exists():
                Social(name=n).logo.save(
                    f"{n.lower()}.png", ContentFile(PNG), save=True
                )

        companies = []
        for i, name in enumerate(COMPANIES):
            email = self.email("employer" if i == 0 else f"hr{i}")
            user = self.make_user(
                email, first_name=name, last_name="HR", role="employer"
            )
            company, _ = Company.objects.get_or_create(
                owner=user,
                defaults={
                    "name": name,
                    "description": f"{name} builds products used by millions of people.",
                    "country": pick(countries),
                    "organization_type": pick(["startup", "private", "public"]),
                    "team_size": pick(["1-10", "10-50", "50-100", "100-200"]),
                    "establishment_year": self.rng.randint(2005, 2022),
                    "location": "Tashkent",
                    "email": email,
                    "phone_number": "+998901234567",
                    "company_web": "https://example.com",
                    "vision": "Make hiring simple and human.",
                },
            )
            companies.append(company)

        if not Job.objects.exists():
            for i, title in enumerate(TITLES * 2):
                lo = pick([500, 800, 1200, 2000])
                Job.objects.create(
                    company=companies[i % len(companies)],
                    title=title,
                    job_role=roles[i % len(roles)],
                    min_salary=lo,
                    max_salary=lo + pick([500, 1000, 1500]),
                    education=pick(edus),
                    experience=pick(EXPERIENCE),
                    type=pick(
                        ["fulltime", "parttime", "remote", "freelance", "internship"]
                    ),
                    vacancy=self.rng.randint(1, 5),
                    expiration_date=timezone.now().date() + timedelta(days=30),
                    level=pick(["entry", "mid", "senior"]),
                    description=f"We are looking for a motivated {title} to join our team.\n\n"
                    "You will work with a friendly, cross-functional group.",
                    responsibilities="- Ship great work\n- Collaborate with the team\n- Improve our processes",
                    tags="remote, team, growth",
                    promote_type=pick(["featured", "featured", "urgent", ""]),
                )

        if not Post.objects.exists():
            for title, category in POSTS:
                Post.objects.create(
                    title=title,
                    category=category,
                    author="MyJob Team",
                    excerpt="Short practical guide with examples and tips.",
                    body=LOREM * 4,
                )

        for i in range(opts["candidates"]):
            user = self.make_user(
                self.email("candidate" if i == 0 else f"cand{i}"),
                first_name=pick(["Aziz", "Dilnoza", "Sardor", "Madina"]),
                last_name=pick(["Karimov", "Aliyeva", "Tursunov"]),
                role="candidate",
            )
            profile, _ = CandidateProfile.objects.get_or_create(
                user=user,
                defaults={
                    "title_headline": pick(
                        ["Frontend Developer", "UI/UX Designer", "Data Analyst"]
                    ),
                    "experience": pick(EXPERIENCE[:4]),
                    "location": "Tashkent",
                    "biography": "Passionate professional looking for new challenges.",
                    "phone_number": "+998909876543",
                },
            )
            profile.educations.add(pick(edus))

        self.stdout.write(
            self.style.SUCCESS(
                f"Demo data ready. employer@{self.domain} / candidate@{self.domain}\n"
                f"Password: {self.password}"
            )
        )

    def email(self, local):
        return f"{local}@{self.domain}"

    def make_user(self, email, **defaults):
        user, created = CustomUser.objects.get_or_create(
            email=email, defaults=dict(email_verified=True, **defaults)
        )
        if created:
            user.set_password(self.password)
            user.save()
        return user
