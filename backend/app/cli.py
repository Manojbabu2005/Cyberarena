"""
FILE: app/cli.py

PURPOSE:
    Command-line management commands (run from the backend folder):

        flask --app run seed-roles
        flask --app run create-admin --email admin@example.com --name "Site Admin"
        flask --app run seed-sample-content --instructor-email admin@example.com
        flask --app run labs-build-image        build the image lab containers use
        flask --app run labs-sweep [--loop]     clean up expired / orphaned labs

WHY create-admin EXISTS:
    Public registration only ever creates Students, and only an Admin can
    grant roles. Something has to create the *first* Admin — this command,
    run by whoever controls the server. The password is prompted (hidden),
    never passed on the command line where shell history would keep it.
"""
import click
from flask import Flask

from app.extensions import db
from app.models import Profile, Role, RoleName, User
from app.security.passwords import hash_password, password_policy_errors
from app.services import audit_service
from app.utils.time import utcnow


def register_cli(app: Flask) -> None:
    @app.cli.command("seed-roles")
    def seed_roles():
        """Create the student / instructor / admin roles if missing."""
        for role in RoleName:
            Role.get_or_create(role.value)
        db.session.commit()
        click.echo("Roles ready: " + ", ".join(r.value for r in RoleName))

    @app.cli.command("create-admin")
    @click.option("--email", required=True)
    @click.option("--name", "full_name", required=True)
    @click.password_option()
    def create_admin(email, full_name, password):
        """Create a verified admin account, or grant admin to an existing user."""
        email = email.strip().lower()
        user = db.session.execute(db.select(User).filter_by(email=email)).scalar_one_or_none()
        if user is None:
            problems = password_policy_errors(password, email)
            if problems:
                raise click.ClickException(" ".join(problems))
            user = User(email=email, full_name=full_name, password_hash=hash_password(password),
                        email_verified_at=utcnow(), profile=Profile(skills=[]))
            user.roles.append(Role.get_or_create(RoleName.STUDENT.value))
            db.session.add(user)
        admin_role = Role.get_or_create(RoleName.ADMIN.value)
        if admin_role not in user.roles:
            user.roles.append(admin_role)
            user.bump_token_version()
        db.session.flush()
        audit_service.record("cli.admin_granted", target_type="user", target_id=user.id)
        db.session.commit()
        click.echo(f"Admin ready: {user.email}")

    @app.cli.command("seed-sample-content")
    @click.option("--instructor-email", required=True, help="Existing instructor/admin who will own the sample courses.")
    def seed_sample_content(instructor_email):
        """Load the labelled sample curriculum (idempotent)."""
        from app.seed.sample_content import seed

        user = db.session.execute(db.select(User).filter_by(email=instructor_email.strip().lower())).scalar_one_or_none()
        if user is None or not user.has_any_role(RoleName.INSTRUCTOR.value, RoleName.ADMIN.value):
            raise click.ClickException("That user does not exist or is not an instructor/admin.")
        created = seed(user)
        click.echo("Created: " + ", ".join(created) if created else "Sample content already present; nothing to do.")

    @app.cli.command("seed-achievements")
    def seed_achievements():
        """Create the default badges (idempotent; edited ones are left alone)."""
        from app.services import achievement_service

        click.echo(f"Created {achievement_service.seed_defaults()} achievement(s).")

    @app.cli.command("award-achievements")
    def award_achievements():
        """Give all learners the badges and certificates they have already earned (safe to repeat)."""
        from app.services import achievement_service, certificate_service
        from app.services.progress import lock_learner

        badges = certificates = 0
        for user_id in db.session.execute(db.select(User.id).where(User.deleted_at.is_(None))).scalars().all():
            lock_learner(user_id)
            certificates += len(certificate_service.issue_missing(user_id))
            db.session.commit()
            badges += len(achievement_service.award(user_id))
        click.echo(f"Awarded {badges} achievement(s) and {certificates} certificate(s).")

    @app.cli.command("labs-build-image")
    def labs_build_image():
        """Build the lab image from labs/images/lab-base (needs Docker)."""
        import docker

        from app.config import ROOT_DIR
        from app.labs.templates import IMAGE

        try:
            image, _logs = docker.from_env().images.build(
                path=str(ROOT_DIR / "labs" / "images" / "lab-base"), tag=IMAGE, rm=True)
        except docker.errors.DockerException as exc:
            raise click.ClickException(f"Is Docker Desktop running? {exc}") from exc
        click.echo(f"Built {IMAGE} ({image.short_id})")

    @app.cli.command("labs-sweep")
    @click.option("--loop", is_flag=True, help="Keep running (for production, next to the web server).")
    def labs_sweep(loop):
        """End expired lab sessions and remove orphaned containers."""
        from app.services import lab_maintenance

        click.echo(lab_maintenance.sweep(app.logger))
        if loop:
            lab_maintenance.run_loop(app)
