
import bcrypt
import yaml
import secrets

from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent

ENV_FILE = ROOT / ".env"

SOURCE_FILE = (
    ROOT / "wazuh" / "single-node"
    / "config" / "wazuh_indexer"
    / "internal_users.yml"
)

OUTPUT_FILE = ROOT / "secrets" / "internal_users.yml"


def load_environment():
    credentials = {}

    for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        line = line.strip()

        if not line or line.startswith("#"):
            continue

        key, separator, value = line.partition("=")

        if separator:
            credentials[key.strip()] = value.strip()

    return credentials


def generate_hash(password):
    return bcrypt.hashpw(
        password.encode("utf-8"),
        bcrypt.gensalt(rounds=12)
    ).decode("utf-8")


def main():
    credentials = load_environment()

    with SOURCE_FILE.open(encoding="utf-8") as file:
        users = yaml.safe_load(file)

    passwords = {
        "admin": credentials["INDEXER_PASSWORD"],
        "kibanaserver": credentials["DASHBOARD_PASSWORD"]
    }

    if not all(passwords.values()):
        raise ValueError("Empty password detected.")

    for username, configuration in users.items():
        if username == "_meta":
            continue

        if not isinstance(configuration, dict):
            continue

        if "hash" not in configuration:
            continue

        # Randomize unused auxiliary account passwords.
        password = passwords.get(username)

        if password is None:
            password = secrets.token_urlsafe(32)

        password_hash = generate_hash(password)

        # Validate the generated hash.
        if not bcrypt.checkpw(
            password.encode("utf-8"),
            password_hash.encode("utf-8")
        ):
            raise RuntimeError(
                f"Hash validation failed: {username}"
            )

        configuration["hash"] = password_hash

        print(f"[OK] Hash configured: {username}")

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        yaml.safe_dump(
            users,
            file,
            sort_keys=False,
            allow_unicode=True
        )

    print("[OK] Credentials configured successfully.")


if __name__ == "__main__":
    main()
