"""Official UK DfT STATS19 lookup dictionaries and regional mappings."""

SEVERITY_MAP: dict[int, str] = {
    1: "Fatal",
    2: "Serious",
    3: "Slight",
}

DAY_OF_WEEK_MAP: dict[int, str] = {
    1: "Sunday",
    2: "Monday",
    3: "Tuesday",
    4: "Wednesday",
    5: "Thursday",
    6: "Friday",
    7: "Saturday",
}

WEATHER_MAP: dict[int, str] = {
    -1: "Unknown",
    1: "Fine no high winds",
    2: "Raining no high winds",
    3: "Snowing no high winds",
    4: "Fine + high winds",
    5: "Raining + high winds",
    6: "Snowing + high winds",
    7: "Fog or mist",
    8: "Other",
    9: "Unknown",
}

ROAD_SURFACE_MAP: dict[int, str] = {
    -1: "Unknown",
    1: "Dry",
    2: "Wet or damp",
    3: "Snow",
    4: "Frost or ice",
    5: "Flood over 3cm deep",
    6: "Oil or diesel",
    7: "Mud",
    9: "Unknown",
}

LIGHT_CONDITIONS_MAP: dict[int, str] = {
    -1: "Unknown",
    1: "Daylight",
    4: "Darkness - lights lit",
    5: "Darkness - lights unlit",
    6: "Darkness - no lighting",
    7: "Darkness - lighting unknown",
}

ROAD_TYPE_MAP: dict[int, str] = {
    -1: "Unknown",
    1: "Roundabout",
    2: "One way street",
    3: "Dual carriageway",
    6: "Single carriageway",
    7: "Slip road",
    9: "Unknown",
    12: "One way street / Slip road",
}

URBAN_RURAL_MAP: dict[int, str] = {
    -1: "Unknown",
    1: "Urban",
    2: "Rural",
    3: "Unallocated",
}

JUNCTION_DETAIL_MAP: dict[int, str] = {
    -1: "Unknown",
    0: "Not at junction",
    1: "Roundabout",
    2: "Mini-roundabout",
    3: "T or staggered junction",
    5: "Slip road",
    6: "Crossroads",
    7: "More than 4 arms",
    8: "Private drive or entrance",
    9: "Other junction",
    13: "T or staggered junction",
    16: "Crossroads",
    17: "More than 4 arms",
    18: "Private drive or entrance",
    19: "Other junction",
    99: "Unknown",
}

CASUALTY_CLASS_MAP: dict[int, str] = {
    1: "Driver or rider",
    2: "Passenger",
    3: "Pedestrian",
}

SEX_MAP: dict[int, str] = {
    -1: "Unknown",
    1: "Male",
    2: "Female",
    9: "Unknown",
}

CASUALTY_TYPE_MAP: dict[int, str] = {
    -1: "Unknown",
    0: "Pedestrian",
    1: "Cyclist",
    2: "Motorcycle <=50cc",
    3: "Motorcycle <=125cc",
    4: "Motorcycle 125-500cc",
    5: "Motorcycle >500cc",
    8: "Taxi / Private hire",
    9: "Car occupant",
    10: "Minibus (8-16 seats)",
    11: "Bus or coach",
    16: "Horse rider",
    17: "Agricultural vehicle",
    18: "Tram occupant",
    19: "Van / Goods <=3.5t",
    20: "Goods 3.5-7.5t",
    21: "Goods >=7.5t",
    22: "Mobility scooter",
    23: "Electric motorcycle",
    33: "E-scooter / Powered transporter",
    90: "Other vehicle",
    97: "Motorcycle - unknown cc",
    98: "Goods - unknown weight",
    99: "Unknown",
}

VEHICLE_TYPE_MAP: dict[int, str] = {
    -1: "Unknown",
    1: "Pedal cycle",
    2: "Motorcycle <=50cc",
    3: "Motorcycle <=125cc",
    4: "Motorcycle 125-500cc",
    5: "Motorcycle >500cc",
    8: "Taxi / Private hire",
    9: "Car",
    10: "Minibus",
    11: "Bus or coach",
    16: "Ridden horse",
    17: "Agricultural vehicle",
    18: "Tram",
    19: "Van / Light goods",
    20: "Goods 3.5-7.5t",
    21: "Heavy goods >=7.5t",
    22: "Mobility scooter",
    23: "Electric motorcycle",
    33: "E-scooter",
    90: "Other vehicle",
    97: "Motorcycle - unknown cc",
    98: "Goods - unknown weight",
    99: "Unknown",
}

VEHICLE_MANOEUVRE_MAP: dict[int, str] = {
    -1: "Unknown",
    1: "Reversing",
    2: "Parked",
    3: "Waiting to go - held up",
    4: "Slowing or stopping",
    5: "Moving off",
    6: "U-turn",
    7: "Turning left",
    8: "Waiting to turn left",
    9: "Turning right",
    10: "Waiting to turn right",
    11: "Changing lane to left",
    12: "Changing lane to right",
    13: "Overtaking moving vehicle - offside",
    14: "Overtaking static vehicle - offside",
    15: "Overtaking - nearside",
    16: "Going ahead left-hand bend",
    17: "Going ahead right-hand bend",
    18: "Going ahead other",
    19: "Going ahead other",
    99: "Unknown",
}

POLICE_FORCE_MAP: dict[int, tuple[str, str]] = {
    1: ("Metropolitan Police", "London"),
    3: ("Cumbria", "North West"),
    4: ("Lancashire", "North West"),
    5: ("Merseyside", "North West"),
    6: ("Greater Manchester", "North West"),
    7: ("Cheshire", "North West"),
    10: ("Northumbria", "North East"),
    11: ("Durham", "North East"),
    12: ("North Yorkshire", "Yorkshire and The Humber"),
    13: ("West Yorkshire", "Yorkshire and The Humber"),
    14: ("South Yorkshire", "Yorkshire and The Humber"),
    16: ("Humberside", "Yorkshire and The Humber"),
    17: ("Cleveland", "North East"),
    20: ("West Midlands", "West Midlands"),
    21: ("Staffordshire", "West Midlands"),
    22: ("West Mercia", "West Midlands"),
    23: ("Warwickshire", "West Midlands"),
    30: ("Derbyshire", "East Midlands"),
    31: ("Nottinghamshire", "East Midlands"),
    32: ("Lincolnshire", "East Midlands"),
    33: ("Leicestershire", "East Midlands"),
    34: ("Northamptonshire", "East Midlands"),
    35: ("Cambridgeshire", "East of England"),
    36: ("Norfolk", "East of England"),
    37: ("Suffolk", "East of England"),
    40: ("Bedfordshire", "East of England"),
    41: ("Hertfordshire", "East of England"),
    42: ("Essex", "East of England"),
    43: ("Thames Valley", "South East"),
    44: ("Hampshire", "South East"),
    45: ("Surrey", "South East"),
    46: ("Kent", "South East"),
    47: ("Sussex", "South East"),
    48: ("City of London", "London"),
    50: ("Devon and Cornwall", "South West"),
    52: ("Avon and Somerset", "South West"),
    53: ("Gloucestershire", "South West"),
    54: ("Wiltshire", "South West"),
    55: ("Dorset", "South West"),
    60: ("North Wales", "Wales"),
    61: ("Gwent", "Wales"),
    62: ("South Wales", "Wales"),
    63: ("Dyfed-Powys", "Wales"),
    99: ("Police Scotland", "Scotland"),
}


def build_sql_case(col: str, mapping: dict[int, str], default: str = "Other / Unknown") -> str:
    """Build a DuckDB SQL CASE expression for integer code -> human label."""
    parts = [f"WHEN {col} = {k} THEN '{v.replace(chr(39), chr(39)*2)}'" for k, v in mapping.items()]
    return f"CASE {' '.join(parts)} ELSE '{default}' END"
