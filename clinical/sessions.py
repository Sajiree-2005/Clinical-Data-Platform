"""Uploaded datasets: validate, build in the background, delete raw files, expire results."""
import os, secrets, shutil, tempfile, threading, time, zipfile
from pathlib import Path
from verify import answer
from .pipeline import Build, FILES
from .query import QueryEngine, RESEARCH

MAX_ZIP, MAX_RAW, TTL = 100 * 2**20, 600 * 2**20, 1800
sessions, busy = {}, threading.Lock()

def extract(archive, target):
    """Copy only the four expected files, under fixed names, within a hard size budget."""
    budget = MAX_RAW
    with zipfile.ZipFile(archive) as bundle:
        for name in FILES:
            found = [i for i in bundle.infolist()
                     if i.filename.split("/")[-1] == f"{name}.csv" and not i.filename.startswith("__MACOSX")]
            if len(found) != 1:
                raise ValueError(f"The zip must contain exactly one {name}.csv")
            with bundle.open(found[0]) as source, open(target / f"{name}.csv", "wb") as sink:
                while chunk := source.read(1 << 20):
                    budget -= len(chunk)
                    if budget < 0: raise ValueError("Unzipped files are larger than 600 MB")
                    sink.write(chunk)

def expire():
    finished = sorted((s["at"], k) for k, s in sessions.items() if s["state"] != "working")
    for position, (at, key) in enumerate(finished):
        if time.time() - at > TTL or position < len(finished) - 2:
            shutil.rmtree(sessions.pop(key)["dir"], ignore_errors=True)

def work(session, raw):
    try:
        data = raw / "data"; data.mkdir()
        session["stage"] = "Unzipping"; extract(raw / "upload.zip", data)
        build = Build(data, session["dir"], key=os.urandom(32))
        build.progress = lambda stage: session.update(stage=stage)
        report = build.run()
        engine = QueryEngine(Path(session["dir"]) / "clinical.db")
        session["stage"] = "Re-counting from the raw files"
        first = engine.count(RESEARCH)
        check = answer(data) == first["count"] if first["released"] else None
        session.update(state="ready", engine=engine, report=report, check=check)
    except (ValueError, zipfile.BadZipFile, SystemExit) as problem:
        session.update(state="failed", stage=str(problem)[:200])
    except Exception:
        session.update(state="failed", stage="The files could not be read. Check they match the expected layout.")
    finally:
        shutil.rmtree(raw, ignore_errors=True)   # identified data never outlives the build
        session["at"] = time.time(); busy.release()

def start(stream, size):
    if not 0 < size <= MAX_ZIP: raise ValueError("Choose a zip under 100 MB")
    if not busy.acquire(blocking=False): raise ValueError("Another dataset is being processed. Try again shortly.")
    raw = Path(tempfile.mkdtemp())
    try:
        expire()
        with open(raw / "upload.zip", "wb") as sink:
            while size:
                chunk = stream.read(min(size, 1 << 20))
                if not chunk: raise ValueError("Upload was interrupted")
                sink.write(chunk); size -= len(chunk)
        sid = secrets.token_urlsafe(18)
        session = sessions[sid] = {"state": "working", "stage": "Received", "dir": tempfile.mkdtemp(), "at": time.time()}
        threading.Thread(target=work, args=(session, raw), daemon=True).start()
        return sid
    except BaseException:
        shutil.rmtree(raw, ignore_errors=True); busy.release(); raise
