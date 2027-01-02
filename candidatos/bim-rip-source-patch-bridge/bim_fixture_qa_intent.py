"""Typed fixture intent only, from an independent native review observation.
No filesystem access, grant, executor, production binding or progress promotion.
"""
import re
PROVIDERS={
 "player-go-r30-logic-fixture/1":("8079ac2e925fbc28cc08aa99ea8265165a82ff3f","af0f5cd8f640bd4785e60b59ae277b0b7eb507d61297c660a02de538c00266ee"),
 "roboficina-r75-geometry-fixture/1":("3434b645c72563f316aa6a8e2da556a449c7d3dc","f58bb59ecbedd577299d97fe4336f9ecb00e1c000d2727fced133f2a8a730b44"),
}
HEX=re.compile(r"[a-f0-9]{64}\Z")
ID=re.compile(r"local-[a-f0-9]{64}\Z")
RECEIPT=re.compile(r"source-patch-[a-f0-9]{64}\Z")
REQUEST=re.compile(r"[A-Za-z0-9_:-]{1,128}\Z")
FLAGS={"fixtureOnly":True,"production":False,"executionConfirmed":False,"objectiveComplete":False,"productionPromotion":False}
def intent(observation,provider):
    if provider not in PROVIDERS or not isinstance(observation,dict):raise ValueError("fixture provider unavailable")
    def valid(pattern,key):
        return isinstance(observation.get(key),str) and pattern.fullmatch(observation[key])
    if not (observation.get("state")=="native_review_receipt_verified" and observation.get("receiptVerified") is True and observation.get("reviewOnly") is True and observation.get("executionConfirmed") is False and observation.get("objectiveComplete") is False and observation.get("productionPromotion") is False and type(observation.get("criteriaAccepted")) is int and observation["criteriaAccepted"]==0 and type(observation.get("dispatches")) is int and observation["dispatches"]==0 and valid(ID,"projectId") and valid(REQUEST,"requestId") and valid(RECEIPT,"receiptId") and valid(HEX,"scopeDigest") and valid(HEX,"baseDigest")):
        raise ValueError("independent review receipt not verified")
    commit,digest=PROVIDERS[provider]
    return {"schema":"bim.fixture-qa-intent/1","projectId":observation["projectId"],"requestId":observation["requestId"],"providerId":provider,"sourceCommit":commit,"sourceDigest":digest,"nativeReceiptId":observation["receiptId"],"nativeScopeDigest":observation["scopeDigest"],"nativeBaseDigest":observation["baseDigest"],**FLAGS}
