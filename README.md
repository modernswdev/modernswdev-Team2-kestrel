# Team 2 Project - "PawLink"

## Links

- **Live demo:** https://pawlink.apps.dcron.in
- **Presentation slides:** [team drive folder](https://drive.google.com/drive/folders/0AHW0BhH7fs0iUk9PVA)
- **Project board:** [Team 2 - PawLink](https://github.com/orgs/modernswdev/projects/16)
- **Meeting records:** [`meetings/`](meetings/) (cadence in [MEETINGS.md](MEETINGS.md))

## Team Members
- Daniel Trimble (dstrimble)
- Billy Spann (billyspann)
- Brandon Wilson (brandowun)
- Elizabeth Lee (elizlee1)
   * Feature #26: Compatibility Matching (Automated Test)
- Mia Diaz Cruz (miadc0117)
- Daniel Cronin (dcronin05)
- Stefany Roman (stefanyromann)

## Tech Stack
- Python
- Flask
- SQLite
- HTML/JS/CSS

## Project Idea
Pet matching app where pet owners build profiles to coordinate park meetups.

## Mission Statement
Our mission is to link pups and people in the real world by simplifying socialization. Matching dogs based on location, size, energy, and temperament, we make community park meetups safer, more predictable, and way more fun. Better matches, better playdates, more tail wags. Welcome to Pawlink.

## Defined roles
PawLink has 2 user roles
Unregistered Users
Registered Users

### Unregistered User
A visitor who has yet to create an account  They can learn what PawLink is, but unable to create matches or meetups until they register
What they can do:
View the front pages to see what Pawlink is about and the idea behind it. 
Ccreate accounts which would be sigining up for Pawlink


What they can't do:
Create or edit a profile
Browse or  match with other pet owners
Create, join, or view park metups

### Registered User
A pet owner who has created an account and is logged in. They have full access to PawLinks core features.

What they can do:
Log in and out
Create and edit their profile and dog's profile (location, size, energy, temperament).
Browse and match with other pet owners based on compatibility 
Coordinate park meetups with their matches.

What they can't do:
Remove users
Edit code via frontend nore backend

## The Problem
Dog owners sometimes find it challenging to find safe, compatible, and predictable playdate partners for their pets.
Traditional dog socialization methods rely almost entirely on random chance. Taking a dog to a public neighborhood park blind relies on the random chance there will be a) another compatible dog and/or b) a safe environment. This creates an environment with three core issues:

Unpredictable Temperaments - Gentle or anxious dogs are routinely exposed to highly aggressive or overly dominant dogs, leading to  fights or psychological trauma.

Pet Size Differences - A hyperactive large breed playing too roughly with a fragile small or medium breed can cause accidental  injuries.

Mismatched Energy Levels - A low-energy dog simply trying to rest can become overwhelmed and defensive when pursued by a high-energy dog.

This unpredictability can lead to injuries and behavioral regression in dogs which ultimately causes owner anxiety and social isolation from the local pet community.

## The Solution
PawLink takes the guesswork out of dog meetups by letting you pre-screen playmates based on personality and size, so you can set up safe, predictable playdates in the real world. Instead of walking into a public park blind, owners use PawLink to build detailed behavioral profiles and schedule perfect playdates before their dogs ever meet:

Compatibility Filtering - Matches potential partners by explicit criteria: location, size, energy levels, and temperament.

Safe Pre-Meeting Communication - Matched owners use messaging to chat, share behavioral nuances, and finalize boundaries safely before committing to an in-person, 1-on-1 meeting.


## Key Features

| Feature | Issue | Pull request | Status |
| :--- | :--- | :--- | :--- |
| **Account registration**: sign up with an email and password | #14 | #35, #42 | ✅ Done |
| **Log in and log out** | #24 | #35 | ✅ Done |
| **Dog profiles**: name, age, sex, ZIP code, size, energy level and temperament | #16 | #45 | ✅ Done |
| **Compatibility matching**: browse dogs ranked by how well they match yours (scoring by Elizabeth Lee) | #26 | #44, #47 | ✅ Done |
| **Blocking**: block a match | #29 | #48 | ✅ Done |
| **Public demo**: try PawLink online in a private sandbox, packaged as a container image | #52 | #50 | ✅ Done |
| **Mobile-first, installable app** | #53 | #54 | ✅ Done |
| **Park meetups**: request a meetup and accept or decline requests | #27 | #54 | ✅ Done |
| **Messaging**: talk with a match before meeting | #28 | #54 | ✅ Done |

## Team Workflow

### Definition of Done

Every pull request is reviewed and approved by a team member who did not write the changes. Each pull request describes what changed and why. A pull request that implements a backlog item links to that Issue, all acceptance criteria on the Issue are met, and all tests pass (enforced by CI).

This Definition of Done will grow to include static analysis in later iterations.

### Communication

Slack (class workspace, Team 2 channel) for async updates and blockers. Google Meet for team meetings. GitHub is the source of truth for work state. Work is tracked through Issue and pull request interaction in comments, reviews and commits.

### Branching Strategy

All work happens on a `feature/`, `bug/` or `docs/` branch. `main` is protected
and accepts changes only through a pull request approved by another teammate.
Branch names start with the prefix and a short description, e.g.
`bug/fix-login-logic-typo`.

| Prefix | Use | Example |
| :--- | :--- | :--- |
| `feature/` | New capability | `feature/user-login` |
| `bug/` | Defect fix | `bug/remove-extra-description` |
| `docs/` | Documentation only | `docs/add-roles-file` |

## Development Setup

Everything runs in your browser. Nothing to install on your computer.

### 1. Open a Codespace

On the repo page: **Code → Codespaces → Create codespace on main**.

The first time takes a few minutes. It's installing everything the project needs. Wait until the terminal at the bottom says it's done.

### 2. Check everything works

    pytest

All tests should pass. If they don't, stop and ask in Slack. It's a setup problem, not you.

---

**Want to see the app running?**

    flask --app app init-db
    flask --app app run --debug

Click **Open in Browser** when it pops up. **Ctrl+C** stops it.

**`pytest: command not found`?** Run `pip install -r requirements.txt`, then try again.

**Working on your own computer instead?** You need Python 3.11+ and git. Clone the repo, run `pip install -r requirements.txt` (in a virtual environment), and the steps above work the same.

**Want some dogs to match against?** `flask --app app seed-demo` adds the three demo dogs from the presentation (Bella, Buddy, Tank). Running it again adds nothing.

## Running the Release Image

The `Dockerfile` builds the image that gets deployed. Building it also runs the whole test suite inside the image, so **if any test fails, the build fails** and no image is produced.

    docker build -t pawlink .
    docker run -p 8000:8000 -e FLASK_SECRET_KEY=change-me -e PAWLINK_SEED_DEMO=1 -v pawlink-data:/data pawlink

Then open <http://localhost:8000>.

| Setting | What it does |
| --- | --- |
| `FLASK_SECRET_KEY` | Signs login sessions. **Set it to a long random value in any real deployment**; without it the app falls back to the insecure `dev` key and logs a warning. |
| `FLASK_PAWLINK_SANDBOX=true` | **Public demo mode**, used by the live site. Each visitor gets a private copy of the app, starts logged in as a demo owner whose dog already has matches, and can register, add dogs and block without anyone else seeing it. A copy nobody has visited for 24 hours is deleted (`FLASK_SANDBOX_HOURS` changes that). The copies live in `/data/sandboxes`. |
| `PAWLINK_SEED_DEMO=1` | Adds the demo dogs on start-up. Safe to leave on: it never adds them twice. |
| `/data` volume | Holds the SQLite database. On start-up the container creates the tables only if the database is empty (`flask --app app ensure-db`), so restarts keep your data. |

The container serves the app with gunicorn on port 8000, runs as an unprivileged user, and reports its health at `/healthz`.

> **AI assistance.** The release image and the demo sandbox were written by Claude (Anthropic) at Daniel Cronin's direction and reviewed by him; files written that way say so in their first lines. Container practices follow Daniel Trimble's examples in [modernswdev/examples](https://github.com/modernswdev/examples), `/healthz` comes from the Module 7 exercise, and the demo data follows Elizabeth Lee's presentation script.

## Running on Kubernetes

The manifests in [`k8s/`](k8s/) run the release image as a Deployment (one pod, health checks on `/healthz`, rolling updates), a Service, a ConfigMap for settings and a PersistentVolumeClaim for the database. On any cluster, for example a local one made with [kind](https://kind.sigs.k8s.io/):

    docker build -t pawlink:local .
    kind create cluster --name pawlink && kind load docker-image pawlink:local --name pawlink
    kubectl apply -f k8s/namespace.yaml
    kubectl -n pawlink create secret generic pawlink-secret --from-literal=FLASK_SECRET_KEY="$(openssl rand -hex 32)"
    kubectl apply -k k8s
    kubectl -n pawlink rollout status deployment/pawlink
    kubectl -n pawlink port-forward service/pawlink 8000:80

Then open <http://localhost:8000>.

It runs **one pod** on purpose: the data is a SQLite file, so a second pod would have its own copy of the database. Running more than one would need a shared database such as Postgres.

**In CI**, the Delivery workflow (`.github/workflows/delivery.yml`) does the same on every pull request: it builds and smoke-tests the image, deploys that exact image to a throwaway kind cluster, checks the app through its Service, performs a rolling restart, and lists `kubectl config current-context` and `kubectl get` in the run summary. On `main` it also publishes the image to the GitHub Container Registry.

> **AI assistance.** The Kubernetes manifests and the Delivery workflow were written by Claude (Anthropic) at Daniel Cronin's direction and reviewed by him. They follow the python-example-project pipeline in Daniel Trimble's [modernswdev/examples](https://github.com/modernswdev/examples).
