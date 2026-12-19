# nfl-player-alerts

Sends a Discord notification when there's NFL news about the players I follow for fantasy football. It checks ESPN's news feed every 30 minutes, keeps only articles tagged with my players, remembers what it has already sent, and runs on AWS Lambda with no laptop involved.

## How it works

```
EventBridge Scheduler (every 30 min)
  -> Lambda (Python 3.13)
       poller.py   fetch ESPN NFL news
       models.py   validate each article with Pydantic, skip bad ones
       matcher.py  keep articles tagged with my players, skip roundups
       store.py    DynamoDB: has this user been sent this article?
       notifier.py Discord webhook (URL read from Parameter Store)
  -> CloudWatch alarms -> SNS -> email
```

| File | Job |
|---|---|
| `app.py` | Entry point. `handler()` for Lambda, `main()` for local runs |
| `poller.py` | Fetches ESPN news and can save the raw response to `data/raw` |
| `models.py` | Pydantic models and `parse_articles()`, which skips invalid articles |
| `matcher.py` | Matches articles to players, decides ALERT / UPDATED / ROUNDUP, sends and records |
| `store.py` | DynamoDB reads and writes (`get_sent_version`, `mark_sent`) |
| `notifier.py` | Sends the Discord message |
| `players.json` | Players to follow, per user, by ESPN athlete ID |
| `build.py` | Builds `build/app.zip` with Linux packages for Lambda |
| `find_players.py` | Looks up ESPN IDs by player name |
| `all_players.py` | Saves every rostered player's ESPN ID to `data/all_players.txt` |
| `terraform/` | DynamoDB, Lambda, IAM, schedule, alarms |
| `bootstrap/` | GitHub OIDC roles for CI (applied once, by hand) |
| `.github/workflows/` | PR checks and deploy-on-merge |

## Alert rules

- **ALERT:** an article tags one of my players, tags 5 or fewer players, and hasn't been sent to me before. Sent to Discord.
- **ROUNDUP:** the article tags more than 5 players. Printed in the logs, never sent.
- **UPDATED:** an article I was already sent has a new `published` date. ESPN reuses IDs for rewritten articles. Printed, not sent.
- **SEEDED:** a `--seed` run (or `{"seed": true}` event) records current articles without sending, to avoid a burst of old news after adding a player.

Delivery is **at-least-once**: the article is recorded only after Discord accepts the message. If a send fails, the run raises an error at the end, so Lambda retries and the missed alert goes out on the next attempt. A rare duplicate is preferred over a missed injury alert.

## Running locally

Requires Python 3.13 and an AWS SSO profile.

```
python -m venv .venv
source .venv/Scripts/activate      # Git Bash on Windows
python -m pip install -r requirements.txt
aws sso login --profile pdf-sandbox
```

`.env` (not committed):

```
TABLE_NAME=nfl-player-alerts-dev-sent
PARAM_PREFIX=/nfl-player-alerts/dev
AWS_DEFAULT_REGION=us-east-2
AWS_PROFILE=pdf-sandbox
```

```
python app.py            # fetch, match, send
python app.py --seed     # record current articles without sending
python matcher.py        # replay the newest saved file in data/raw
python find_players.py "Bijan Robinson" "Bucky Irving"
```

Local runs use the same DynamoDB table and Discord webhook as Lambda.

## Adding a player or user

1. Find the ESPN ID with `find_players.py` or `data/all_players.txt`, and add it to `players.json` as a number, not a string.
2. For a new user, create a SecureString parameter named `/nfl-player-alerts/dev/discord-webhook-<user>` in Parameter Store. The Lambda's IAM policy already allows `discord-webhook-*`.
3. Merge to `main` to deploy, then run the Lambda once with `{"seed": true}`.

## Infrastructure

Region `us-east-2`. State lives in the shared S3 state bucket under `nfl-player-alerts/dev/terraform.tfstate`.

| Resource | Purpose |
|---|---|
| DynamoDB `nfl-player-alerts-dev-sent` | Sent-alert record. Key: `user` + `article_id` |
| Lambda `nfl-player-alerts-dev` | Runs `app.handler`, zip package |
| IAM role (Lambda) | `GetItem`/`PutItem` on the table, `GetParameter` on the webhooks, write its own logs |
| EventBridge schedule | `rate(30 minutes)`, set by `var.schedule`, with its own role that can only invoke the Lambda |
| Alarm `-errors` | 3 or more errors in an hour (a run that fails all retries) |
| Alarm `-not-running` | Fewer than 1 run in an hour, missing data counts as a problem |
| SNS topic | Emails alarm and recovery notices |

The Discord webhook is created by hand in Parameter Store, not in Terraform, so the secret never lands in state or shell history.

## CI/CD

GitHub Actions signs in to AWS with OIDC, so no AWS keys are stored in GitHub.

- **PR checks** (`pr.yml`): builds the zip, `terraform fmt -check`, `validate`, and `plan` with a read-only role. The plan is posted to the job summary.
- **Deploy** (`deploy.yml`): on merge to `main`, builds, plans, applies with the deploy role, then invokes the Lambda once as a smoke test.

GitHub settings: variables `AWS_PLAN_ROLE_ARN` and `AWS_DEPLOY_ROLE_ARN`, secret `ALERT_EMAIL`.

## Decisions

- **Python over TypeScript:** to learn Python. Performance is the same for a job that mostly waits on the network.
- **One Lambda, separate files:** fetching and matching stay in separate modules, but run in one process so they don't need S3 to hand off data.
- **Zip over a container image:** no large dependencies like Chromium. Packages are downloaded as Linux builds because `pydantic_core` contains compiled code.
- **Discord over ntfy:** ntfy messages never reached the iPhone lock screen. Discord's did.
- **ESPN athlete tags over name matching:** exact, but only as good as ESPN's tagging.

## Known limitations

- ESPN's API is unofficial and can change without notice. Pydantic validation makes that fail loudly instead of silently.
- Untagged players are missed. An article can name a player in its headline without tagging him.
- News only. No injury designations or practice reports yet.
- Team defenses can't be followed, since they aren't athletes.
- Changing `players.json` requires a deploy.
- Every CI build produces a new zip hash because of file timestamps, so each deploy updates the Lambda even when the code is unchanged.
- Intended for personal use. A public service would need licensed data.

## Next

- Injury status and practice participation alerts (Sleeper, ESPN injuries)
- A faster blurb source (RotoWire RSS)
- A replay tool that injects failures from saved responses
- Followed players in DynamoDB, then an API and UI