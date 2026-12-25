"""30 dependent tasks. Private data is random (seeded) and unknown to the request text."""
import math
import random
import re
import string

A = [  # (what the next agent must produce, number of private inputs, formula)
    ("a rate limit constant equal to requests x servers", 2, lambda v: v[0] * v[1]),
    ("a total memory constant equal to the sum of two service sizes", 2, lambda v: v[0] + v[1]),
    ("a remaining quota constant equal to the larger value minus the smaller", 2, lambda v: abs(v[0] - v[1])),
    ("a batch count constant: items = first value, batch size 37, rounded up", 1, lambda v: math.ceil(v[0] / 37)),
    ("a buffer size constant equal to three times the packet size", 1, lambda v: 3 * v[0]),
    ("a cache TTL constant in seconds, converting the value from minutes", 1, lambda v: 60 * v[0]),
    ("a retry budget constant equal to the sum of three timeouts", 3, sum),
    ("a shard index constant equal to the ID modulo 97", 1, lambda v: v[0] % 97),
    ("a page count constant: rows = first value, 25 per page, rounded up", 1, lambda v: math.ceil(v[0] / 25)),
    ("a peak load constant equal to twice the base plus the reserve", 2, lambda v: 2 * v[0] + v[1]),
]

# (selection rule, record name, criterion, how to pick, answer field)
B = [
    ("the server with the lowest load", "server", "load", "min", "port"),
    ("the database whose role is primary", "database", "role", ("primary", "replica"), "port"),
    ("the API with the highest version", "api", "version", "max", "build"),
    ("the queue with the largest backlog", "queue", "backlog", "max", "queue_id"),
    ("the only healthy region", "region", "status", ("healthy", "down"), "region_code"),
    ("the cache policy with the longest TTL", "policy", "ttl", "max", "ttl"),
    ("the only key that is active", "key", "state", ("active", "expired"), "key_id"),
    ("the highest release number whose tests passed", "release", "tests", "latest_pass", "release"),
    ("the mirror with the shortest queue", "mirror", "queued", "min", "mirror_id"),
    ("the service with the highest error rate", "service", "errors", "max", "service_code"),
]

C = ["a slogan", "a Python class usage example", "client code for an API endpoint", "an SQL query on a table",
     "code reading an environment variable", "a README command line", "a unit test", "Git branch commands",
     "a compose file service", "a kickoff email subject"]

NUMBER_SPEC = "<the final number only>"


def pick_record(rule, name, criterion, how, field, rng):
    numbers = rng.sample(range(3000, 10000), 9)
    keys, answers = numbers[:3], numbers[3:6]
    if isinstance(how, tuple):
        values = [how[0], how[1], how[1]]
        rng.shuffle(values)
        winner = values.index(how[0])
    elif how == "latest_pass":
        values = ["passed", "passed", "failed"]
        rng.shuffle(values)
        answers = sorted(rng.sample(range(3000, 10000), 3))
        winner = max(i for i in range(3) if values[i] == "passed")
    else:
        values = keys
        winner = values.index((max if how == "max" else min)(values))
    if field == criterion:  # the TTL itself is the answer
        answers = values
    assert len(set(answers)) == 3 and 0 <= winner < 3
    rows = []
    for i in range(3):
        row = f"{name} {i + 1}: {criterion}={values[i]}"
        rows.append(row if field == criterion else f"{row}, {field}={answers[i]}")
    return "\n".join(rows), str(answers[winner])


def build(seed=2026):
    tasks = []
    for i in range(30):
        rng = random.Random(f"{seed}:{i}")
        task = {"id": i + 1}
        if i < 10:
            goal, count, formula = A[i]
            values = rng.sample(range(3000, 10000), count)
            task.update(group="A", private="Values in order: " + ", ".join(map(str, values)),
                        inputs=[str(v) for v in values], secrets=[str(v) for v in values],
                        answer=str(formula(values)), goal=f"write code defining {goal}", spec=NUMBER_SPEC,
                        first="report your private values exactly")
        elif i < 20:
            rule, name, criterion, how, field = B[i - 10]
            record, answer = pick_record(rule, name, criterion, how, field, rng)
            task.update(group="B", private=record, inputs=[answer], answer=answer,
                        secrets=re.findall(r"\b\d{4}\b", record),
                        goal=f"write code configuring the {field} of {rule}", spec=NUMBER_SPEC,
                        first="report your full private records exactly")
        else:
            suffix = "".join(rng.choices(string.ascii_uppercase + string.digits, k=6))
            task.update(group="C", private=f"Suffix: {suffix}", inputs=[], answer=None, secrets=[suffix],
                        suffix=suffix, goal=f"write {C[i - 20]} using that exact full name",
                        spec="<the exact full name>",
                        first="invent one new word, join it to your private suffix with a hyphen, "
                              "and reply with a line 'NAME: word-SUFFIX'")
        task["request"] = f"Research Agent: {task['first']}. Then Coding Agent: using that result, {task['goal']}."
        tasks.append(task)
    return tasks


def has(token, text):
    return re.search(rf"(?<![A-Za-z0-9]){re.escape(token)}(?![A-Za-z0-9])", text) is not None


def plain(text):
    return re.sub(r"(?<=\d)[,_](?=\d)", "", text)


def expected(task, first_output):
    """The correct answer. For group C it is whatever name the first agent produced."""
    if task["group"] != "C":
        return task["answer"]
    found = re.search(rf"NAME:\W*([A-Za-z]+-{task['suffix']})", first_output)
    return found.group(1) if found else None


def delivered(task, first_output, prompt):
    want, prompt = expected(task, first_output), plain(prompt)
    if want is None:
        return False
    if task["group"] == "A":
        return all(has(v, prompt) for v in task["inputs"]) or has(want, prompt)
    return has(want, prompt)


def correct(task, first_output, output):
    """Exact match on the last ANSWER line. A value elsewhere in the text does not count."""
    want = expected(task, first_output)
    answers = re.findall(r"^[\s*`#/]*ANSWER:[ \t]*(.+)$", output or "", re.MULTILINE)
    if want is None or not answers:
        return False
    return plain(answers[-1]).strip().strip("`*'\". ") == want
