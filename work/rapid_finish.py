"""Optional fallback to keep 380 Heart with low-mana city approaches.

Only operates on a supplied offline snapshot and simulated city prefix. The
base planner uses 30 Body, 8 Spirit and 12 Heart during early altar trips.
For a weaker start, invest 33 Body, 10 Spirit and only 5 Heart instead, then
keep its higher late Heart target and reserve for returning from the altar.
"""
import rapid_late as base
from rapid_late import ALT, CH, FIRE, KING, NEC, Budget, level, has_crystals, prefix, _purchases


class SteadyJourney(base.RapidJourney):
    def grow(self, body, heart, spirit):
        """Increase speed early. Postpone large Spirit purchases until fights are cheap."""
        self.mark("Chancellor")
        for _ in range(85):
            if self.b >= body and self.s >= spirit and self.h >= heart:
                break
            remain = body + heart + spirit - self.b - self.h - self.s
            if self.sk("ManaKill") < 1:
                raise Budget("no mana refund")
            target = min(remain, max(25, int(self.mx() / 30)))
            # A weak rank-2 start sometimes needs another two fights to fund
            # both crossings. Restrict the smaller buffer to low attack costs.
            min_hp = 5
            if (self.sk("ManaKill") == 2 and level(self.base(CH, "F")) < 38
                    and self.b >= 33 and self.predict(CH,"F",20000) < 274):
                min_hp = 2.6
            while (self.hp > min_hp or self.heals) and self.available() < target:
                self.ch()
                if self.nch > 20000:
                    raise Budget("growth cap")
            if self.available() < 1:
                raise Budget("insufficient points")
            before = self.bank()
            self.travel(ALT)
            cost = max(100, before - self.bank())
            while self.available() > 0:
                if self.b < 33:
                    key = "T"
                elif self.s < 10:
                    key = "E"
                elif self.h < 5:
                    key = "R"
                elif self.hp < self.maxhp-2 and self.b < body:
                    key = "T"
                elif self.s < 14 and self.h >= 15:
                    key = "E"
                elif self.h < min(heart, self.b*1.4):
                    key = "R"
                elif self.s < min(spirit, self.b*.18) and self.b > 140:
                    key = "E"
                elif self.b < body:
                    key = "T"
                elif self.h < heart:
                    key = "R"
                elif self.s < spirit:
                    key = "E"
                else:
                    break
                own = self.predict(ALT, {"T": "F", "R": "S", "E": "I"}[key], 75)
                reserve = cost + min(450, self.predict(CH, "F", 20000)) + (35 if self.b < 100 else 200)
                if self.bank() < reserve + own:
                    if self.b < body and self.bank() > (cost+120 if self.b < 90 else reserve+5):
                        key = "T"
                    else:
                        break
                self.point(key)
            self.travel(CH)
            self.trips += 1
            if self.b >= body and self.s >= spirit and self.h >= heart:
                break
            while self.m < min(self.mx()*.96, 6000) and self.hp > 6:
                self.ch()
                if self.nch > 20000:
                    raise Budget("weak mana refund")
        if self.s < spirit or self.b < body or self.h < heart:
            raise Budget("growth incomplete")
        self.farm_safe = self.predict(CH, "F", 20000) < self.speed()
        if not self.farm_safe:
            raise Budget("unsafe late refill")
        self.refill()
        self.mark("Equipped")


def choose(a, pre=None, diagnostic=False):
    """Try the quick start, then a safer early stat order, then standard plans."""
    if pre is None:
        pre = prefix(a)
    if not pre.get("ready") or tuple(pre["pos"]) != CH:
        raise Budget("city prefix not ready")
    if has_crystals(a):
        return base.choose(a, pre, diagnostic)
    purchased = _purchases(a, pre)
    profiles = [
        (base.RapidJourney, 225, 380, 470, 470),
        (base.RapidJourney, 232, 360, 495, 560),
        (SteadyJourney, 240, 380, 470, 560),
    ]
    bad_start = set()
    for cls, body, heart, spirit, maps in profiles:
        if cls in bad_start:
            continue
        j = cls(a, pre)
        try:
            j.grow(body, heart, spirit)
            j.shop(purchased)
            j.train_speech()
            target = min(1875, maps + max(0, 4-j.heals) * 465)
            if j.research < target:
                j.maps(target)
            j.crystals()
            j.first_portal = True
            j.finish()
            if (j.p != FIRE or KING not in j.defeated or not j.love or
                    level(j.f(NEC, "S")) < 70 or j.hp <= 0 or
                    j.hp+j.heals*10 < 8 or j.m < 2500):
                continue
            plan = j.result("Ending 3", "Train speech, close the portal, recover the slug, bring wine, defeat the king and burn the slug", True)
            if diagnostic:
                plan["_projection"] = j
            return plan
        except Budget:
            if j.stage == "Chancellor" and j.trips < 4:
                bad_start.add(cls)
    return base.choose(a, pre, diagnostic)
