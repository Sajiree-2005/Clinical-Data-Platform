"""Turn RxNorm product descriptions into generic ingredient names."""
import re
BRANDS = {
 "yaz":"drospirenone / ethinyl estradiol","seasonique":"ethinyl estradiol / levonorgestrel",
 "levora":"ethinyl estradiol / levonorgestrel","natazia":"dienogest / estradiol valerate",
 "trinessa":"ethinyl estradiol / norgestimate","ortho tri-cyclen":"ethinyl estradiol / norgestimate",
 "camila":"norethindrone","errin":"norethindrone","jolivette":"norethindrone",
 "estrostep fe":"ethinyl estradiol / norethindrone","norinyl":"mestranol / norethindrone",
 "mirena":"levonorgestrel","kyleena":"levonorgestrel","liletta":"levonorgestrel",
 "nuvaring":"ethinyl estradiol / etonogestrel","pulmozyme":"dornase alfa","verzenio":"abemaciclib",
 "24hr nicotine":"nicotine","acetaminophen/hydrocodone":"acetaminophen / hydrocodone"}
SALTS = r"\b(hydrochloride|hydrocholoride|sodium|potassium|sulfate|maleate|citrate|bitartrate|monohydrate|hydrobromide|succinate|bromide)\b"

def generic(description: str) -> str:
    text = re.sub(r"\[.*?\]|\(.*?\)", " ", description).strip().lower()
    for brand, name in BRANDS.items():
        if text.startswith(brand) or f" {brand} " in text:
            return name
    parts = []
    for part in text.split(" / "):
        part = re.sub(r"^(nda\d+\s+|abuse-deterrent\s+|[\d.]+\s*(hr|ml|actuat)\s+)+", "", part)
        part = re.split(r"\s\d", part)[0]
        if part != "sodium chloride":
            part = re.sub(SALTS, "", part)
        parts.append(" ".join(part.split()))
    return " / ".join(sorted(p for p in parts if p))
