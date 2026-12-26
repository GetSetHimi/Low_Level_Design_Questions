"""
=====================================================================
 PARKING LOT - Low Level Design (Beginner Friendly, Single File)
=====================================================================

Ye file samajhne ka tareeka:
  1. Neeche top se bottom padho - har class ke upar comment hai.
  2. Sabse neeche `if __name__ == "__main__":` block hai - yahan se
     program shuru hota hai. Wahan se bhi ulta padh sakte ho.
  3. `python3 parking_one_file.py` chala ke output dekho.

Kisne kya kiya (big picture):
  - Vehicle   = gaadi (car/bike/truck) jismein type aur number hota hai
  - Spot      = ek parking jagah (chhoti/medium/badi), occupied ya free
  - Level     = ek floor (manzil) jismein bahut saare spots hote hain
  - Ticket    = parking slip (gaadi + kahan park hui, uska record)
  - ParkingLot= poora parking lot (levels ko manage karta hai)
"""

from dataclasses import dataclass, field   # dataclass = chhota sa class likhne ka shortcut
from datetime import datetime               # ticket kab mili, ye rakhne ke liye
from enum import Enum, auto                 # Enum = sirf fixed set of values (jaise 3 type)
from itertools import count                 # count(1), count(2)... automatically badhta hai
from threading import Lock                  # Lock = ek saath 2 log na kar sakein (thread safety)


# =====================================================================
# 1) VEHICLE - gaadi ka data
# =====================================================================

class VehicleType(Enum):
    """
    Enum ka matlab: ismein sirf ye 3 values ho sakti hain, kuch aur nahi.
    auto() khud 1, 2, 3 jaisi value de deta hai.
    """
    BIKE = auto()    # value -> 1
    CAR = auto()     # value -> 2
    TRUCK = auto()   # value -> 3


@dataclass
class Vehicle:
    """
    dataclass likhne ka fayda: khud se __init__ nahi likhna padta.
    Vehicle(type=VehicleType.CAR, number="MH-12-AB-1234") - bas itna kaafi.

    ye 2 cheezein hoti hain har vehicle mein:
      - type   : kaisi gaadi hai (BIKE/CAR/TRUCK)
      - number : license plate number (gaadi ka pehchan)
    """
    type: VehicleType
    number: str

    def __str__(self) -> str:
        # ye tab chalta hai jab hum print(vehicle) karein - dikhne ka tareeka
        return f"{self.type.name}({self.number})"


# =====================================================================
# 2) PARKING SPOT - ek individual parking jagah
# =====================================================================

class SpotType(Enum):
    """
    Ek spot kitni badi hai - yeh decide karta hai kaunsi gaadi aa sakti hai.
    """
    SMALL = auto()    # sirf bike
    MEDIUM = auto()   # bike + car
    LARGE = auto()    # sab kuch (bike, car, truck)

    def fits(self, vehicle_type: VehicleType) -> bool:
        """
        Kya ye spot is vehicle type ko fit kar sakta hai?

        LOGIC (ye hi main "LLD" wala decision hai):
          - LARGE spot  -> hamesha True (sab aa sakte hain)
          - MEDIUM spot -> sirf BIKE aur CAR aa sakte hain
          - SMALL spot  -> sirf BIKE aa sakta hai

        is() ka matlab == jaisa hai, but Enum ke liye ye theek rehta hai.
        """
        if self is SpotType.LARGE:
            return True
        if self is SpotType.MEDIUM:
            return vehicle_type in (VehicleType.BIKE, VehicleType.CAR)
        return vehicle_type is VehicleType.BIKE


class ParkingSpot:
    """
    Ek parking spot.

    ENCAPSULATION ka example:
      - _occupied aur _vehicle UNDERSCORE se shuru hain -> "private" maana
        jaata hai, bahar se koi seedha mat badlo.
      - Bahar sirf `occupied` property (read) aur `park()/free()` (change)
        ke through chhed sakte ho.
      - Isse data galat haath se kharab nahi hota.
    """

    def __init__(self, spot_id: int, spot_type: SpotType) -> None:
        self.spot_id = spot_id          # jaise 1001, 1002... unique id
        self.spot_type = spot_type      # SMALL/MEDIUM/LARGE
        self._occupied = False          # abhi khali hai?
        self._vehicle = None            # kaunsi gaadi khadi hai (ya None)

    @property
    def occupied(self) -> bool:
        # property = bahar se `spot.occupied` padh sakte ho, but likh nahi sakte
        return self._occupied

    @property
    def vehicle(self):
        return self._vehicle

    def fits(self, vehicle: Vehicle) -> bool:
        """
        Kya IS spot mein ye gaadi lag sakti hai?
        Do condition: spot KHADI ho + spot BADI enough ho.
        """
        return (not self._occupied) and self.spot_type.fits(vehicle.type)

    def park(self, vehicle: Vehicle) -> None:
        """Gaadi lagao - agar koi shart tooti hai to ERROR (galat use)."""
        if self._occupied:
            raise RuntimeError(f"Spot {self.spot_id} pehle se bhara hai")
        if not self.spot_type.fits(vehicle.type):
            raise RuntimeError(
                f"Spot {self.spot_id} ({self.spot_type.name}) mein {vehicle} fit nahi hoga"
            )
        # Sab checks pass -> ab state badlo
        self._occupied = True
        self._vehicle = vehicle

    def free(self) -> Vehicle:
        """Spot khali karo - gaadi wapas return karti hai."""
        if not self._occupied or self._vehicle is None:
            raise RuntimeError(f"Spot {self.spot_id} pehle se khali hai")
        vehicle = self._vehicle
        self._occupied = False   # wapas khali
        self._vehicle = None     # koi gaadi nahi
        return vehicle

    def __repr__(self) -> str:
        # print ke liye chhota sa readable form
        state = f"{self._vehicle} khadi" if self._occupied else "free"
        return f"Spot({self.spot_id}, {self.spot_type.name}, {state})"


# =====================================================================
# 3) TICKET - parking slip
# =====================================================================

@dataclass
class Ticket:
    """
    Ticket milti hai jab gaadi park hoti hai.
    Ismein hota hai:
      - ticket_id : unique number (1, 2, 3... auto badhta hai)
      - vehicle   : kaunsi gaadi
      - spot      : kahan park hui
      - issued_at : kab
      - closed    : gate se nikal gayi ki nahi
    """

    vehicle: Vehicle
    spot: ParkingSpot
    issued_at: datetime = field(default_factory=datetime.now)
    ticket_id: int = field(init=False)          # __init__ mein lena nahi hai, baad mein set hoga
    _closed: bool = field(default=False, init=False, repr=False)

    # Class-level counter -> har nayi ticket ek nayi id legi (1, 2, 3...)
    # ye sabhi tickets ke beech SHARED hota hai kyunki class ka hai, object ka nahi
    _counter = count(1)

    def __post_init__(self):
        # dataclass ke __init__ ke turant baad ye chalta hai
        self.ticket_id = next(self._counter)    # next() -> 1 phir 2 phir 3...

    @property
    def closed(self) -> bool:
        return self._closed

    def close(self) -> None:
        """Ticket band karo - doosri baar close par ERROR."""
        if self._closed:
            raise RuntimeError(f"Ticket {self.ticket_id} pehle se close ho chuki hai")
        self._closed = True

    def __str__(self) -> str:
        status = "CLOSED" if self._closed else "OPEN"
        return f"Ticket #{self.ticket_id} [{status}] {self.vehicle} -> spot {self.spot.spot_id}"


# =====================================================================
# 4) LEVEL - ek manzil (floor)
# =====================================================================

class Level:
    """
    Ek floor jismein spots ki ek row hoti hai.

    Level ka kaam:
      - spots rakhna
      - "kya is gaadi ke liye jagah hai?" poochhna
      - park karna (agar jagah ho)
    """

    def __init__(self, floor_number: int, spot_layout: list) -> None:
        """
        floor_number: 1, 2, 3...
        spot_layout : ek list jismein har spot ka SpotType ho,
                      jaise [SMALL, SMALL, MEDIUM, LARGE]

        Spot ID ka formula: floor_number * 1000 + serial number
          -> Level 1 ke spots: 1001, 1002, 1003...
          -> Level 2 ke spots: 2001, 2002, 2003...
          Isse IDs kabhi clash nahi hongi (unique rahengi).
        """
        self.floor_number = floor_number
        self.spots = [
            ParkingSpot(spot_id=floor_number * 1000 + i, spot_type=spot_type)
            for i, spot_type in enumerate(spot_layout, start=1)
            # ↑ list comprehension = for loop ka chhota sa roop
        ]

    def get_available_spots(self, vehicle: Vehicle) -> list:
        """Sirf wo spots jo KHAALI hain AUR is gaadi ko FIT karte hain."""
        return [spot for spot in self.spots if spot.fits(vehicle)]

    def find_spot(self, vehicle: Vehicle):
        """Pehla fitting spot do, na mile to None."""
        available = self.get_available_spots(vehicle)
        return available[0] if available else None

    def park_vehicle(self, vehicle: Vehicle):
        """
        Is floor par gaadi lagao.
        Return: Ticket agar jagah mili, None agar floor bhara.
        """
        spot = self.find_spot(vehicle)
        if spot is None:
            return None                # jagah nahi mili
        spot.park(vehicle)             # spot ki state badlo
        return Ticket(vehicle=vehicle, spot=spot)   # slip banao

    @property
    def free_count(self) -> int:
        """Kitne spots abhi khaali hain."""
        return sum(1 for spot in self.spots if not spot.occupied)

    def __repr__(self) -> str:
        return f"Level(floor={self.floor_number}, free={self.free_count}/{len(self.spots)})"


# =====================================================================
# 5) ALLOCATION STRATEGY - kaunsa spot chunna hai? (Strategy Pattern)
# =====================================================================
#   Ye "Strategy Pattern" hai: RULE ko alag class mein rakha hai taaki
#   baad mein aap rule BADAL DO baki code chhune ke bina.
#   Example: ab "pehla khaali", kal "sabse bada spot pehle" - sirf object
#   badlo, parking_lot.py jaisa koi code badlega nahi.

from abc import ABC, abstractmethod   # ABC = Abstract Base Class (template class)


class AllocationStrategy(ABC):
    """Har strategy ko ye method implement karna hoga - template."""

    @abstractmethod
    def select(self, spots: list, vehicle: Vehicle):
        """Diye gaye spots mein se ek chuno (ya None)."""
        ...


class FirstAvailableStrategy(AllocationStrategy):
    """RULE 1: jo pehla fitting khaali spot mile, wahi le lo."""

    def select(self, spots: list, vehicle: Vehicle):
        for spot in spots:
            if spot.fits(vehicle):
                return spot      # pehla mil gaya - ruk jao
        return None              # koi nahi mila


class LargestSpotFirstStrategy(AllocationStrategy):
    """
    RULE 2: sabse BADA spot pehle do.
    Ye kyun achha hai? Chhote spots bach jate hain chhoti gaadiyon ke liye.
    (max() ke saath key= -> kis field se compare karna hai)
    """

    def select(self, spots: list, vehicle: Vehicle):
        candidates = [s for s in spots if s.fits(vehicle)]
        if not candidates:
            return None
        return max(candidates, key=lambda s: s.spot_type.value)
        # SpotType ka value bada -> bada spot. LARGE=3 > MEDIUM=2 > SMALL=1


# =====================================================================
# 6) PARKING LOT - sabse bada manager (Facade + Singleton)
# =====================================================================

class ParkingLot:
    """
    Poora system yahan se control hota hai.

    SINGLETON = duniya mein sirf EK hi ParkingLot hoga.
      - __new__ tab chalta hai jab aap `ParkingLot()` likhte ho
      - hum khud se object nahi banate, purana wala hi return karte hain
      - double-checked locking = ek saath 2 threads ne bulaaya,
        tab bhi sirf 1 object banega

    FACADE = bahar ka user sirf ye 4 kaam kare:
      add_level(), park_vehicle(), free_spot(), get_available_spots()
    Andar ka jhanjhat (levels, spots, strategy) usko dikhna nahi chahiye.
    """

    _instance = None        # class variable -> single copy sabke liye
    _lock = Lock()          # lock object (thread safety ke liye)

    def __new__(cls):
        # __new__ = naya object banane se PEHLE wala chalne wala method
        if cls._instance is None:            # pehli baar? (bina lock ke check)
            with cls._lock:                  # lock lo - aur koi andar na aaye
                if cls._instance is None:    # phir se check (double-check)
                    cls._instance = super().__new__(cls)   # asli object banao
        return cls._instance                 # hamesha wahi ek object

    def __init__(self, strategy=None):
        # NOTE: __init__ har baar chalta hai (jab bhi ParkingLot() likhein),
        # isliye guard lagaya hai - warna data dobara dobara reset ho jata
        if getattr(self, "_initialized", False):
            return                          # pehle se init ho chuka - bahar jao
        self.levels = []                          # Level ki list
        self.strategy = strategy or FirstAvailableStrategy()   # default rule
        self._open_tickets = {}                   # {ticket_id: Ticket}
        self._initialized = True

    # ---------- SETUP ----------
    def add_level(self, level: Level) -> None:
        """Lot mein nayi manzil jodo."""
        self.levels.append(level)

    # ---------- POOCHH (read only, kuch badalta nahi) ----------
    def find_spot(self, vehicle: Vehicle):
        """
        Is gaadi ke liye jagah DHUNDHO, but gaadi mat lagao.
        Har level par strategy se poochhte hain - pehla jawab mil jaye to wahi.
        """
        for level in self.levels:
            spot = self.strategy.select(level.spots, vehicle)
            if spot is not None:
                return spot          # jagah mil gayi
        return None                  # poora lot bhara

    def get_available_spots(self, vehicle: Vehicle) -> list:
        """Saare levels ki khaali + fitting spots ek list mein."""
        return [
            spot
            for level in self.levels
            for spot in level.get_available_spots(vehicle)
        ]

    # ---------- KAAM (state badalta hai) ----------
    def park_vehicle(self, vehicle: Vehicle):
        """
        MAIN FUNCTION: gaadi park karo.

        Flow:
          1. Lock lo (ek saath 2 log park na kar lein)
          2. Jagah dhoondo
          3. Na mili -> None return (lot full)
          4. Mili -> spot.park() karo, Ticket banao, track mein daalo
          5. Ticket return karo
        """
        with self._lock:
            spot = self.find_spot(vehicle)
            if spot is None:
                return None                      # LOT FULL
            spot.park(vehicle)                   # spot bhara do
            ticket = Ticket(vehicle=vehicle, spot=spot)
            self._open_tickets[ticket.ticket_id] = ticket   # record rakho
            return ticket

    def free_spot(self, ticket: Ticket) -> Vehicle:
        """
        MAIN FUNCTION 2: gaadi nikalo.

        Flow:
          1. Lock lo
          2. Check: ticket pehle se band to nahi? (double-free guard)
          3. Spot khali karo -> gaadi wapas milti hai
          4. Ticket band karo + record se hatao
        """
        with self._lock:
            if ticket.closed:
                raise RuntimeError(
                    f"Ticket {ticket.ticket_id} pehle se close ho chuki hai"
                )
            vehicle = ticket.spot.free()   # spot khali -> gaadi wapas
            ticket.close()                 # ticket invalid
            self._open_tickets.pop(ticket.ticket_id, None)   # record se hatao
            return vehicle

    # ---------- JANKARI ----------
    @property
    def free_count(self) -> int:
        return sum(level.free_count for level in self.levels)

    @property
    def total_spots(self) -> int:
        return sum(len(level.spots) for level in self.levels)

    def __repr__(self) -> str:
        return (
            f"ParkingLot(levels={len(self.levels)}, "
            f"free={self.free_count}/{self.total_spots})"
        )


# =====================================================================
# 7) DEMO - yahan se program shuru hota hai
#    (python3 parking_one_file.py chalao aur output padho)
# =====================================================================

if __name__ == "__main__":
    # ---- STEP 1: Lot banao (singleton - koi aur ParkingLot() likhe to yahi milega) ----
    lot = ParkingLot()
    print("=" * 60)
    print("STEP 1: Parking lot banaya")
    print("=" * 60)

    # ---- STEP 2: 2 manzilein add karo, har manzil mein spots ka layout ----
    #   Level 1: 2 chhote (bike), 3 medium (car), 1 large (truck)
    lot.add_level(Level(floor_number=1, spot_layout=[
        SpotType.SMALL, SpotType.SMALL,
        SpotType.MEDIUM, SpotType.MEDIUM, SpotType.MEDIUM,
        SpotType.LARGE,
    ]))
    #   Level 2: 1 chhota, 2 medium, 2 large
    lot.add_level(Level(floor_number=2, spot_layout=[
        SpotType.SMALL, SpotType.MEDIUM, SpotType.MEDIUM,
        SpotType.LARGE, SpotType.LARGE,
    ]))
    print(f"Levels add kiye -> {lot}")
    print(f"Spot IDs dekho: {[s.spot_id for s in lot.levels[0].spots]}")
    print()

    # ---- STEP 3: Gaadiyan banao ----
    car1 = Vehicle(type=VehicleType.CAR, number="MH-12-AB-1234")
    # ↑ Vehicle(type=..., number=...) ek object banata hai aur car1 mein daal deta hai
    truck = Vehicle(type=VehicleType.TRUCK, number="MH-12-TK-9999")
    bike1 = Vehicle(type=VehicleType.BIKE, number="MH-12-BK-0001")
    car2 = Vehicle(type=VehicleType.CAR, number="MH-12-CD-5678")
    bike2 = Vehicle(type=VehicleType.BIKE, number="MH-12-BK-0002")

    print("=" * 60)
    print("STEP 2: Pehle sirf JAGAH DHOONDO (bina park kiye)")
    print("=" * 60)
    spot = lot.find_spot(car1)
    print(f"Car ke liye mili: {spot}")   # medium spot 1003 milna chahiye
    print()

    # ---- STEP 4: Ek ek karke park karo ----
    print("=" * 60)
    print("STEP 3: Gaadiyan park karo")
    print("=" * 60)
    tickets = {}     # number -> ticket (baad mein free ke liye chahiye)
    for v in [car1, truck, bike1, car2, bike2]:
        ticket = lot.park_vehicle(v)
        if ticket:
            tickets[v.number] = ticket
            print(f"  PARKED : {ticket}")
        else:
            print(f"  REJECTED: {v} (lot full)")
    print(f"\nAb: {lot}")
    print()

    # ---- STEP 5: Har type ke liye khaali spots ----
    print("=" * 60)
    print("STEP 4: Har vehicle type ke liye available spots")
    print("=" * 60)
    for probe_type in [VehicleType.BIKE, VehicleType.CAR, VehicleType.TRUCK]:
        probe = Vehicle(type=probe_type, number="PROBE")
        ids = [s.spot_id for s in lot.get_available_spots(probe)]
        print(f"  {probe_type.name:6} -> {ids}")
    # Output dekh kar samjho:
    #   BIKE  sabse zyada jagah paata hai (chhote spots bhi chalein)
    #   TRUCK sirf LARGE spots par (1005 ab bhara hai, isliye 2004, 2005)
    print()

    # ---- STEP 6: Ek gaadi nikalo ----
    print("=" * 60)
    print("STEP 5: Ticket de kar spot free karo")
    print("=" * 60)
    t = tickets["MH-12-AB-1234"]
    freed_vehicle = lot.free_spot(t)
    print(f"  Free hui: {freed_vehicle}")
    print(f"  Ab: {lot}")

    # ---- STEP 7: Double-free guard ----
    try:
        lot.free_spot(t)       # doosri baar free karne ki koshish
    except RuntimeError as e:
        print(f"  GUARD: {e}")

    # ---- STEP 8: Khali hui jagah dobara istemaal ----
    new_car = Vehicle(type=VehicleType.CAR, number="MH-12-EF-7777")
    t2 = lot.park_vehicle(new_car)
    print(f"  Reuse: {t2}")
    print()
    print(f"Final: {lot}")
