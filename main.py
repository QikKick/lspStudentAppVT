"""
LCA Tool for Students - Solar Panel Environmental Impact Calculator

A comprehensive Life Cycle Assessment (LCA) application built with Kivy for educational purposes.
This tool calculates and visualizes the environmental impact of solar panels throughout their lifecycle,
including production, transportation, usage, and end-of-life treatment.

Author: VILNIUS TECH
Version: 2.0
License: Educational Use
"""

from __future__ import annotations

import json, os, sys
import math
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

import os, sys
os.environ.setdefault("KIVY_NO_ARGS", "1")   # stop Kivy from parsing argv
os.environ.setdefault("KIVY_GL_BACKEND", "sdl2")
os.environ.setdefault("KIVY_LOG_LEVEL", "info")  # avoid TRACE spam

def resource_path(*parts):
    base = getattr(sys, "_MEIPASS", os.path.abspath(os.path.dirname(__file__)))
    return os.path.join(base, *parts)



def install_dependencies():
    import importlib
    # In a frozen EXE: never try to pip-install
    if getattr(sys, "frozen", False):
        try:
            importlib.import_module("kivy")
        except ImportError:
            raise RuntimeError("Kivy missing in build. Rebuild the EXE including Kivy.")
        return
    # (Optional) in script mode you can auto-install, or just skip entirely
    # I recommend skipping to avoid surprises.


def app_main():
    # Import Kivy ONLY inside this function
    import os, sys
    from kivy.app import App
    from kivy.lang import Builder
    from kivy.uix.screenmanager import ScreenManager
    # from kivy.core.window import Window  # ok to use here
    # Window.size = (1800, 1080)

    # Frozen-safe asset paths
    BASE_DIR = getattr(sys, "_MEIPASS", os.path.abspath("."))
    kv_path   = os.path.join(BASE_DIR, "LCAApp.kv")
    data_path = os.path.join(BASE_DIR, "data", "materials.json")

    class Root(ScreenManager):
        pass

    class LCAApp(App):
        def build(self):
            return Builder.load_file(resource_path("LCAApp.kv"))

    LCAApp().run()

from kivy.app import App
from kivy.clock import Clock
from kivy.core.text import Label as CoreLabel

from kivy.factory import Factory
from kivy.graphics import Color, Line, Rectangle
from kivy.lang import Builder
from kivy.properties import BooleanProperty
from kivy.uix.screenmanager import Screen, ScreenManager
from kivy.uix.stencilview import StencilView



# Application Constants
class Config:
    """Application configuration constants."""

    # Default destination for transport calculations
    DESTINATION = ("Vilnius, Lithuania", 54.6872, 25.2797)

    # Solar panel characteristics by material (kg/m²)
    PANEL_MASS_DENSITY: Dict[str, float] = {
        "Silicis": 20.0,        # Crystalline silicon panels
        "Perovskitas": 12.0,    # Thin-film technology
        "CdTe": 14.0,           # Cadmium telluride thin-film
        "CIGS": 13.0,           # Copper indium gallium selenide
    }

    # Manufacturing utilization rates (yield efficiency)
    DEFAULT_UTILIZATION: Dict[str, float] = {
        "Silicis": 0.88,
        "Perovskitas": 0.85,
        "CdTe": 0.90,
        "CIGS": 0.87,
    }

    # Transport emission factors (kg CO2 per tonne-km)
    TRANSPORT_CO2_FACTORS: Dict[str, float] = {
        "Sunkvežimis": 0.1,     # Truck transport
        "Geležinkelis": 0.03,   # Rail transport
        "Laivas": 0.015,        # Ship transport
        "Lėktuvas": 0.6,        # Air transport
    }

    # Predefined location coordinates (lat, lon)
    PREDEFINED_LOCATIONS: Dict[str, Tuple[float, float]] = {
        "Kinija": (35.8617, 104.1954),
        "Vokietija": (51.1657, 10.4515),
        "Lietuva": (55.1694, 23.8813),
    }

    # Lithuanian solar energy parameters
    SOLAR_IRRADIANCE_KWH_M2_YEAR = 1101.89  # kWh/m²/year
    GRID_CO2_FACTOR = 0.3254  # kg CO2e/kWh (AIB 2023 residual mix)
    PANEL_LIFESPAN_YEARS = 10

    # Waste treatment emission factors (GHG Protocol Cat.5)
    WASTE_EF_KG_PER_KG: Dict[str, float] = {
        "Sąvartynas": 0.497,        # kg CO2e/kg (UK DEFRA 2024)
        "Deginimas (EfW)": 0.006,   # kg CO2e/kg (preparation/transport only)
        "Perdirbimas": 0.00641,     # kg CO2e/kg (preparation only)
    }

    # Earth radius for distance calculations
    EARTH_RADIUS_KM = 6371.0

    # API configuration
    NOMINATIM_TIMEOUT = 5
    USER_AGENT = 'LCAApp/2.0'

# Global materials cache
_materials_cache: Optional[Dict[str, Any]] = None

def get_materials():
    """
    Load and cache materials data from JSON file with singleton pattern.

    Working Principle:
    1. Uses global MATERIALS_CACHE for singleton pattern (loads once, reuses everywhere)
    2. First call reads 'data/materials.json' and stores in memory
    3. Subsequent calls return cached data without file I/O
    4. Contains material properties: CO2 factors, recyclability, utilization rates

    Technical Implementation:
    - Global variable ensures single instance across entire application
    - JSON.load() parses file into Python dictionary structure
    - Cache persists for application lifetime (no re-reading)
    - Returns complete materials database for lookup operations

    Data Structure:
    - Key: Material name (e.g., "Silicis", "Perovskitas")
    - Value: Dictionary with environmental_impact, recyclability, manufacturing data
    """
    global _materials_cache
    if _materials_cache is None:
        with open(resource_path("data", "materials.json"), "r", encoding="utf-8") as f:
            _materials_cache = json.load(f)
    return _materials_cache

def fmt(val: float) -> str:
    """
    Format numbers with thousands separator and 2 decimals for display.

    Working Principle:
    1. Uses Python's built-in formatting to add commas for thousands
    2. Forces 2 decimal places for consistent number presentation
    3. Replaces standard comma with Unicode thin space for better readability
    4. Returns string ready for UI display

    Technical Implementation:
    - f"{val:,.2f}" creates comma-separated format with 2 decimals
    - replace() substitutes comma with Unicode thin space (\u202f)
    - Thin space provides visual separation without confusion
    - Handles all numeric types through float conversion

    Example:
    - Input: 1234.5678 → Output: "1 234.57"
    - Input: 0.1 → Output: "0.10"
    """
    s = f"{val:,.2f}"
    return s.replace(",", "\u202f")

def calculate_saved_co2(area_m2, efficiency_percent, solar_irradiance_kwh_m2_year=Config.SOLAR_IRRADIANCE_KWH_M2_YEAR, grid_co2_factor=Config.GRID_CO2_FACTOR, lifespan_years=Config.PANEL_LIFESPAN_YEARS):
    """
    Calculate CO2 savings from solar energy generation over the panel's lifespan.

    Working Principle:
    1. Converts efficiency percentage to decimal for calculations
    2. Calculates annual energy generation using solar irradiance formula
    3. Converts energy to CO2 savings using grid emission factor
    4. Projects savings over entire panel lifespan (default 10 years)
    5. Uses Lithuanian-specific data for realistic regional calculations

    Mathematical Formula:
    MCO2 = Qmet × fCO2 = Gmet × A × η × fCO2 × years
    Where:
    - Gmet: Solar irradiance (1101.89 kWh/m²/year for Lithuania)
    - A: Panel area (m²)
    - η: Panel efficiency (decimal)
    - fCO2: Grid CO2 factor (0.3254 kg CO2e/kWh for Lithuania, AIB 2023 residual mix)
    - years: Lifespan (10 years default)

    Technical Implementation:
    - All parameters have scientifically-based defaults for Lithuania
    - Calculations use energy industry standard formulas
    - Returns total CO2 savings over panel lifetime
    - Accounts for realistic solar conditions and grid composition
    """
    efficiency_decimal = efficiency_percent / 100.0
    annual_energy_kwh = solar_irradiance_kwh_m2_year * area_m2 * efficiency_decimal
    annual_co2_saved = annual_energy_kwh * grid_co2_factor
    total_co2_saved = annual_co2_saved * lifespan_years
    return total_co2_saved

def geocode(address):
    """
    Convert address string to GPS coordinates using OpenStreetMap API.

    Working Principle:
    1. URL-encodes address string for safe HTTP transmission
    3. Parses JSON response to extract latitude and longitude
    4. Returns coordinates as float tuple or (None, None) if failed
    5. Uses timeout and error handling for robust network operations

    Technical Implementation:
    - urllib.parse.quote() handles special characters in addresses
    - Custom User-Agent header identifies application to API
    - 5-second timeout prevents hanging on slow connections
    - Try/except block handles network errors, API failures, parsing errors
    - Returns None values on any failure for safe error handling

    API Details:
    - Uses Nominatim free geocoding service
    - Respects API usage policies with reasonable requests
    - JSON format provides structured, parseable responses
    - First result used (highest confidence match)
    """
    url = "https://nominatim.openstreetmap.org/search?format=json&q=" + urllib.parse.quote(address)
    req = urllib.request.Request(url, headers={'User-Agent': Config.USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=Config.NOMINATIM_TIMEOUT) as resp:
            data = json.loads(resp.read().decode())
        if data:
            return float(data[0]['lat']), float(data[0]['lon'])
    except Exception:
        pass
    return None, None

def haversine(lon1, lat1, lon2, lat2):
    """
    Calculate great-circle distance between two points on Earth using Haversine formula.

    Working Principle:
    1. Converts all coordinates from degrees to radians for trigonometric calculations
    2. Applies Haversine formula to calculate angular distance
    3. Multiplies by Earth's radius to get distance in kilometers
    4. Accounts for Earth's spherical shape (ignores ellipsoid for simplicity)
    5. Returns straight-line distance "as the crow flies"

    Mathematical Formula:
    a = sin²(Δφ/2) + cos φ1 ⋅ cos φ2 ⋅ sin²(Δλ/2)
    c = 2 ⋅ atan2(√a, √(1−a))
    d = R ⋅ c
    Where:
    - φ = latitude, λ = longitude, R = Earth's radius (6371 km)
    - Δφ = lat2 - lat1, Δλ = lon2 - lon1

    Technical Implementation:
    - Uses Earth radius of 6371.0 km (standard approximation)
    - math.radians() converts degrees to radians efficiently
    - Trigonometric functions handle spherical geometry
    - Result accurate to within ~0.5% for most distances
    - Suitable for transport distance calculations in LCA
    """
    R = Config.EARTH_RADIUS_KM
    lon1, lat1, lon2, lat2 = map(math.radians, [lon1, lat1, lon2, lat2])
    dlon = lon2 - lon1
    dlat = lat2 - lat1
    a = math.sin(dlat/2)**2 + math.cos(lat1)*math.cos(lat2)*math.sin(dlon/2)**2
    return R * 2 * math.asin(math.sqrt(a))


class MaterialSelectionScreen(Screen):
    """Selection form with live validation for area-based solar panel LCA."""
    form_valid = BooleanProperty(False)

    def on_kv_post(self, base_widget):
        """
        Initialize the material selection screen after KV file is loaded.

        Working Principle:
        1. Loads materials from JSON data file using get_materials() function
        2. Populates the material spinner dropdown with available material options
        3. Binds validation function to all input fields for real-time form validation
        4. Sets up event listeners that trigger whenever user changes any input
        5. Performs initial validation check to set correct form state

        Technical Details:
        - Uses Factory pattern to access materials data cache
        - Binds to text property changes for immediate feedback
        - Handles optional custom_location field with safety check
        - Ensures form validation runs on every user interaction
        """
        materials = get_materials()
        self.ids.material_spinner.values = list(materials.keys())

        self.ids.material_spinner.bind(text=self.update_form_valid)
        self.ids.input_location.bind(text=self.update_form_valid)
        self.ids.input_mass.bind(text=self.update_form_valid)
        self.ids.input_efficiency.bind(text=self.update_form_valid)
        self.ids.waste_treatment.bind(text=self.update_form_valid)
        if 'custom_location' in self.ids:
            self.ids.custom_location.bind(text=self.update_form_valid)

        self.update_form_valid()

    def update_form_valid(self, *args):
        """
        Validate all form inputs and update the form_valid property.

        Working Principle:
        1. Material Validation: Checks if selected material exists in materials database
        2. Location Validation:
           - For predefined locations: validates against allowed list
           - For custom location ("Kita…"): ensures minimum 3 characters entered
        3. Numeric Validation:
           - Area input: must be positive number (> 0)
           - Efficiency input: must be positive number (> 0)
        4. Updates form_valid BooleanProperty which controls UI button state

        Technical Implementation:
        - Uses try/except blocks for safe numeric conversion
        - Handles both predefined and custom location scenarios
        - Sets form_valid to True only when ALL validations pass
        - Form remains invalid if any single field fails validation

        Data Flow:
        User Input → Field Validation → Boolean Logic → UI State Update
        """
        materials = get_materials()
        mat_text = self.ids.material_spinner.text
        mat_ok = mat_text in materials.keys()

        loc_text = self.ids.input_location.text
        if loc_text == 'Kita…':
            custom = self.ids.custom_location.text.strip() if 'custom_location' in self.ids else ''
            loc_ok = len(custom) > 2
        else:
            allowed = [v for v in self.ids.input_location.values if v != 'Kita…']
            loc_ok = loc_text in allowed

        try:
            area = float(self.ids.input_mass.text)
        except Exception:
            area = 0.0

        try:
            efficiency = float(self.ids.input_efficiency.text)
        except Exception:
            efficiency = 0.0

        self.form_valid = mat_ok and loc_ok and area > 0 and efficiency > 0


class CompareScreen(Screen):
    def on_enter(self):
        """
        Main calculation engine that performs complete LCA analysis when screen loads.

        Working Principle - Data Collection Phase:
        1. Retrieves all user inputs from the selection screen
        2. Safely converts string inputs to numeric values with error handling
        3. Loads material properties from materials database
        4. Extracts recyclability scores for end-of-life calculations

        Working Principle - Mass Calculation Phase:
        1. Converts solar panel area (m²) to total material mass (kg)
        2. Uses material-specific density constants (kg/m²):
           - Silicon: 20.0 kg/m² (crystalline silicon panels)
           - Perovskite: 12.0 kg/m² (thin-film technology)
           - CdTe: 14.0 kg/m² (cadmium telluride thin-film)
           - CIGS: 13.0 kg/m² (copper indium gallium selenide)
        3. Calculates manufacturing utilization rates (yield efficiency)
        4. Determines effective material mass vs waste material mass

        Working Principle - Production Emissions:
        1. Retrieves CO2 emission factors from materials database
        2. Applies emission factor only to effective material mass
        3. Accounts for manufacturing waste in separate calculation

        Working Principle - Transport Emissions:
        1. Geocoding: Converts location names to GPS coordinates
        2. Distance Calculation: Uses Haversine formula for great-circle distance
        3. Transport Mode Factors (kg CO2 per tonne-km):
           - Truck: 0.1 (road transport, most common)
           - Rail: 0.03 (efficient for long distances)
           - Ship: 0.015 (most efficient for international transport)
           - Plane: 0.6 (highest emissions, fastest delivery)
        4. Formula: CO2 = transport_factor × (mass_tonnes) × (distance_km)

        Working Principle - Recycling Credits:
        1. Product Recycling: Credit for recycling finished solar panels
        2. Waste Recycling: Optional credit for recycling manufacturing waste
        3. Credit Formula: -0.2 kg CO2/kg × material_mass × recycling_rate
        4. Negative values represent CO2 savings from avoiding virgin material production

        Working Principle - Solar Energy Benefits:
        1. Uses Lithuanian solar irradiance data (1101.89 kWh/m²/year)
        2. Calculates annual energy generation: irradiance × area × efficiency
        3. Converts to CO2 savings using grid emission factor (0.42 kg CO2/kWh)
        4. Projects savings over 10-year panel lifespan
        5. Formula: CO2_saved = annual_energy × grid_factor × lifespan_years

        Working Principle - UI Updates:
        1. Creates visual diagram showing all emission sources and savings
        2. Populates scrollable results list with detailed calculations
        3. Generates methodology explanation for transparency
        4. Exports complete calculation data to JSON for analysis

        Technical Implementation:
        - Exception handling for all numeric conversions
        - Fallback values for missing data (prevents crashes)
        - Modular calculation structure (easy to modify factors)
        - Real-time debug output for development and verification
        """
        sel = self.manager.get_screen('select')
        material = sel.ids.material_spinner.text
        location = sel.ids.input_location.text
        custom_location = sel.ids.custom_location.text.strip() if 'custom_location' in sel.ids else ''
        mode = sel.ids.transport_mode.text
        waste_treatment = sel.ids.waste_treatment.text  # Get user-selected waste treatment method

        try:
            area_m2 = float(sel.ids.input_mass.text)
        except ValueError:
            area_m2 = 0.0

        try:
            efficiency_percent = float(sel.ids.input_efficiency.text)
        except ValueError:
            efficiency_percent = 0.0

        materials = get_materials()
        recycle_rate = materials.get(material, {}).get("recyclability", {}).get("score", 0.0)

        # Convert area to mass using solar panel mass density (kg/m²)
        panel_mass_density_kg_m2 = Config.PANEL_MASS_DENSITY
        mass_density = panel_mass_density_kg_m2.get(material, 15.0)
        total_material_mass_kg = area_m2 * mass_density

        # Manufacturing utilization (yield)
        default_utilization = Config.DEFAULT_UTILIZATION

        utilization_rate = (
            materials.get(material, {})
            .get("manufacturing", {})
            .get("utilization", default_utilization.get(material, 0.85))
        )
        utilization_rate = max(0.0, min(1.0, utilization_rate))

        effective_material_mass_kg = total_material_mass_kg * utilization_rate
        waste_material_mass_kg = total_material_mass_kg - effective_material_mass_kg

        # Production emissions
        impact = materials.get(material, {}).get("environmental_impact", {})
        production_co2_factor = impact.get("CO2_kg_per_kg", impact.get("CO2_kg_per_kWh", 0))
        production_emissions = production_co2_factor * effective_material_mass_kg

        # Transport distance calculation
        predefined_locations = Config.PREDEFINED_LOCATIONS

        info_lines = []
        origin_coords = None

        if location == 'Kita…' and custom_location:
            lat, lon = geocode(custom_location)
            if lat is None:
                info_lines.append(f"Nepavyko geokoduoti '{custom_location}'. Atstumas nustatytas į 0 km.")
            else:
                origin_coords = (lat, lon)
        else:
            origin_coords = predefined_locations.get(location)

        dest_name, dest_lat, dest_lon = Config.DESTINATION
        if origin_coords is None:
            distance_km = 0.0
            origin_label = "nežinoma"
        else:
            src_lat, src_lon = origin_coords
            distance_km = haversine(src_lon, src_lat, dest_lon, dest_lat)
            origin_label = custom_location if location == 'Kita…' and custom_location else location

        info_lines.append(f"Atstumas ~{fmt(distance_km)} km, režimas: {mode}, kryptis: {origin_label} -> {dest_name}")

        # Transport emissions
        transport_co2_factors = Config.TRANSPORT_CO2_FACTORS

        transport_factor = transport_co2_factors.get(mode, 0.1)
        transport_emissions = transport_factor * (total_material_mass_kg / 1000.0) * distance_km

        # Waste treatment emissions according to GHG Protocol Category 5
        # Use user-selected waste treatment method from the UI
        waste_emissions = calc_waste_emissions_cat5(
            waste_material_mass_kg=total_material_mass_kg,  # End-of-life waste of entire panel
            recycle_rate=recycle_rate,
            waste_treatment=waste_treatment  # Use the actual selected method
        )

        # Solar energy CO2 savings
        solar_co2_savings = calculate_saved_co2(area_m2, efficiency_percent)

        # Total lifecycle CO2 emissions (GHG Protocol compliant)
        total_co2_emissions = (
            production_emissions +
            transport_emissions +
            waste_emissions -
            solar_co2_savings
        )

        # Debug output
        print(f"DEBUG: Medžiaga={material}, Vieta={location}, Režimas={mode}")
        print(f"DEBUG: Plotas={area_m2} m², Efektyvumas={efficiency_percent}%")
        print(f"DEBUG: Masės tankis={mass_density} kg/m², Bendra masė={total_material_mass_kg:.2f} kg")
        print(f"DEBUG: Panaudojamumas={utilization_rate*100:.1f}%, Efektyvi masė={effective_material_mass_kg:.2f} kg")
        print(f"DEBUG: Sutaupyta CO2 (saulės energija)={solar_co2_savings:.2f} kg")
        print(f"DEBUG: Bendros emisijos={total_co2_emissions:.2f} kg CO2e")

        # JSON export
        output_data = {
            "material": material,
            "location": custom_location if location == 'Kita…' else location,
            "transport_mode": mode,
            "area_m2": area_m2,
            "efficiency_percent": efficiency_percent,
            "panel_mass_density_kg_m2": mass_density,
            "total_material_mass_kg": total_material_mass_kg,
            "utilization_rate": utilization_rate,
            "effective_material_mass_kg": effective_material_mass_kg,
            "waste_material_mass_kg": waste_material_mass_kg,
            "production_emissions": production_emissions,
            "transport_emissions": transport_emissions,
            "waste_emissions": waste_emissions,  # Add waste emissions
            "solar_co2_savings": solar_co2_savings,
            "total_emissions": total_co2_emissions,
        }

        with open('last_comparison.json', 'w') as f:
            json.dump(output_data, f, indent=2)

        # Results display
        self.ids.total_value.text = f"{fmt(total_co2_emissions)} kg CO2e"


        # Create and add the CO2 diagram in its own card
        diagram_card = Factory.Card()
        diagram_card.size_hint_y = None
        diagram_card.height = 450  # height for the simple diagram
        diagram_card.pos_hint = {'center_x': 0.5}  # Center the card itself

        # Always use the simple, clear diagram
        diagram_widget = CO2DiagramWidget(size_hint_y=None, height=400)
        diagram_widget.set_data(
            production=production_emissions,
            transport=transport_emissions,
            usage_savings=solar_co2_savings,
            waste=waste_emissions,  # Pass waste emissions instead of recycling
        )
        diagram_card.add_widget(diagram_widget)

        # Put the diagram into the dedicated slot under the total card
        slot = self.ids.diagram_slot
        slot.clear_widgets()
        slot.add_widget(diagram_card)

        # Now populate the existing results container with numerical data only
        container = self.ids.results_container
        container.clear_widgets()

        # Remove the old diagram code that was adding to results_container
        results_rows = [
            ("Gamyba", production_emissions, (0.1, 0.2, 0.25, 1)),
            (f"Panaudojamumas ({material})", utilization_rate * 100.0, (0.12, 0.5, 0.25, 1)),
            ("Bendra medžiagų masė", total_material_mass_kg, (0.1, 0.2, 0.25, 1)),
            ("Efektyvi masė (gamyboje)", effective_material_mass_kg, (0.1, 0.2, 0.25, 1)),
            ("Atliekos (gamyboje)", waste_material_mass_kg, (0.35, 0.2, 0.2, 1)),
            ("Transportas", transport_emissions, (0.1, 0.2, 0.25, 1)),
            ("Atliekų tvarkymas", waste_emissions, (0.2, 0.4, 0.8, 1)),  # Add waste CO2 emissions
            (f"Saulės energijos taupymas (10 m.)", -solar_co2_savings, (0.1, 0.7, 0.3, 1)),
        ]

        for name, value, color in results_rows:
            if "Panaudojamumas" in name:
                suffix = " %"
            elif any(k in name for k in ("masė", "mase", "medžiagų", "Atliekos", "Atliekų")):
                suffix = " kg"
            else:
                suffix = " kg CO2e"

            widget = Factory.ResultsValue(text=f"{name}: {fmt(value)}{suffix}")
            widget.color = color
            container.add_widget(widget)

        # Methodology note
        methodology_text = (
            f"Metodika: Saulės baterijos plotas ({area_m2} m²) konvertuojamas į masę pagal medžiagos tankį "
            f"({mass_density} kg/m²). Gamybos CO2 taikomas tik efektyviai masei "
            f"(panaudojamumas: {utilization_rate*100:.0f}%). "
            f"Transporto faktoriai: Sunkvežimis=0.10, Geležinkelis=0.03, Laivas=0.015, Lėktuvas=0.60 kg CO2/t·km. "
            f"Atliekų tvarkymas pagal GHG Protocol Cat.5: mišrus ({recycle_rate*100:.0f}% perdirbimas, "
            f"{(1-recycle_rate)*100:.0f}% sąvartynas). EF: Perdirbimas=0.00641, Sąvartynas=0.497 kg CO2e/kg. "
            f"Saulės energijos taupymas skaičiuojamas 10 metų laikotarpiui pagal Lietuvos duomenis "
            f"(Gmet=1101.89 kWh/m²/metai, fCO2=0.3254 kg CO2e/kWh, AIB 2023)."
        )

        container.add_widget(Factory.ResultsHint(text=methodology_text))
        self.ids.info_label.text = "\n".join(info_lines)


class CO2DiagramWidget(StencilView):
    """Simple, clear bar chart that anyone can understand."""

    def __init__(self, **kwargs):
        """
        Initialize the CO2 diagram widget with default values and setup.

        Working Principle:
        1. Inherits from StencilView for efficient canvas-based drawing
        2. Initializes all CO2 data variables to zero (safe defaults)
        3. Creates a Clock trigger for efficient redrawing when data changes
        4. Binds to size and position changes for responsive layout

        Technical Implementation:
        - Uses Clock.create_trigger for performance optimization (batches redraws)
        - StencilView provides clipping and layered drawing capabilities
        - All CO2 values start at zero to prevent calculation errors
        - Event binding ensures diagram updates when widget is resized

        Data Structure:
        - production_co2: Manufacturing emissions (positive value)
        - transport_co2: Transportation emissions (positive value)
        - usage_co2: Solar energy savings (negative value)
        - waste_co2: Waste processing emissions (positive value)
        """
        super().__init__(**kwargs)
        self.production_co2 = 0
        self.transport_co2 = 0
        self.usage_co2 = 0  # Solar savings (negative)
        self.waste_co2 = 0  # Changed from recycling_co2 to waste_co2
        self._redraw_ev = Clock.create_trigger(self.draw_diagram)
        self.bind(size=self._redraw_ev, pos=self._redraw_ev)

    def set_data(self, production, transport, usage_savings, waste):
        """
        Update the diagram with new CO2 data and trigger redraw.

        Working Principle:
        1. Accepts CO2 values for all lifecycle phases
        2. Stores production and transport as positive emissions
        3. Converts usage_savings to negative value (represents CO2 savings)
        4. Stores waste emissions as positive value (represents CO2 impact)
        5. Triggers immediate redraw to update visual representation

        Data Transformation:
        - production: Direct assignment (manufacturing emissions)
        - transport: Direct assignment (transportation emissions)
        - usage_savings: Converted to negative (-abs()) to represent savings
        - waste: Direct assignment (waste processing emissions)

        Technical Details:
        - Uses Clock trigger for efficient batched updates
        - Ensures usage_savings is always negative for visual consistency
        - No validation needed as drawing code handles zero/invalid values
        """
        self.production_co2 = production
        self.transport_co2 = transport
        self.usage_co2 = -abs(usage_savings)  # Ensure negative for savings
        self.waste_co2 = waste  # Changed from recycling_co2 to waste_co2
        self._redraw_ev()

    def set_scale_mode(self, mode: str):
        """
        Set the scaling mode for the diagram (currently always linear).

        Working Principle:
        1. Accepts scale mode parameter (for future extensibility)
        2. Currently ignores input and always uses linear scaling
        3. Triggers redraw to apply any scaling changes

        Design Decision:
        - Linear scaling chosen for educational clarity and simplicity
        - Logarithmic scaling was removed as it confused users
        - Method kept for potential future scaling options

        Technical Implementation:
        - Method signature matches original complex scaling system
        - Simplified to always use proportional linear scaling
        - Maintains API compatibility for future enhancements
        """
        # Always use simple linear scale
        self._redraw_ev()

    def draw_diagram(self, *args):
        """
        Render a horizontal bar chart CO2 impact diagram using Kivy's canvas system.

        Working Principle - Horizontal Layout:
        1. Shows individual CO2 impacts as horizontal bars
        2. Positive values (production, transport, waste) shown as bars extending right
        3. Negative values (solar savings) shown as bars extending left
        4. All bars start from a common vertical axis
        5. Clear labels and values for each component

        Visual Design:
        - Different colors for each impact type
        - Horizontal bars for easy comparison
        - Clear value labels on each bar
        - Summary total at bottom
        """
        self.canvas.clear()

        if self.width <= 0 or self.height <= 0:
            return

        def draw_text(text, x, y, font_size=16, color=(0, 0, 0, 1)):
            lbl = CoreLabel(text=text, font_size=font_size, color=color)
            lbl.refresh()
            tex = lbl.texture
            Color(1, 1, 1, 1)
            Rectangle(texture=tex, pos=(x, y), size=tex.size)
            return tex.size

        with self.canvas:
            # White background
            Color(1, 1, 1, 1)
            Rectangle(pos=self.pos, size=self.size)

            # Border
            Color(0.7, 0.7, 0.7, 1)
            Line(rectangle=(self.x, self.y, self.width, self.height), width=2)

            # Title - centered with larger font
            title_text = "CO2 POVEIKIS APLINKAI"
            title_size = draw_text(title_text, 0, 0, 24, (0, 0, 0, 1))  # Increased from 20 to 24
            title_x = self.center_x - title_size[0] / 2  # Center the title
            draw_text(title_text, title_x, self.top - 50, 24, (0, 0, 0, 1))

            # Horizontal bar data - positive values first, then negative
            positive_items = [
                ("GAMYBA:", self.production_co2, (0.8, 0.2, 0.2, 1)),
                ("TRANSPORTAS:", self.transport_co2, (0.9, 0.5, 0.1, 1)),
                ("ATLIEKŲ TVARKYMAS:", self.waste_co2, (0.2, 0.4, 0.8, 1)),
            ]

            negative_items = [
                ("SAULĖS ENERGIJOS TAUPYMAS:", self.usage_co2, (0.1, 0.7, 0.1, 1)),
            ]

            all_items = positive_items + negative_items

            # Find max value for scaling
            max_val = max(abs(val) for _, val, _ in all_items)
            if max_val == 0:
                max_val = 1

            # Calculate layout - centered design
            y_start = self.top - 100
            bar_height = 50
            bar_spacing = 80
            max_bar_width = min(400, self.width * 0.4)  # Limit bar width and make responsive

            # Center the entire chart horizontally
            chart_width = 600  # Total width needed for the chart
            chart_start_x = self.center_x - chart_width / 2

            # Center line for bars (vertical axis) - now centered in the widget
            center_x = self.center_x

            # Draw center line
            Color(0.5, 0.5, 0.5, 1)
            Line(points=[center_x, self.y + 60, center_x, self.top - 60], width=1)
            draw_text("0", center_x - 10, self.top - 80, 16, (0.5, 0.5, 0.5, 1))  # Increased from 12 to 16

            for i, (name, value, color_rgba) in enumerate(all_items):
                y = y_start - (i * bar_spacing)

                # Label on the left - positioned relative to center with larger font
                label_x = center_x - 200  # Moved further left to accommodate larger text
                draw_text(name, label_x, y - 15, 20, (0, 0, 0, 1))  # Increased from 16 to 20

                # Calculate bar width and position
                bar_width = abs(value) / max_val * max_bar_width
                bar_width = max(bar_width, 5)  # Minimum width

                if value >= 0:
                    # Positive value - bar extends to the right from center
                    bar_x = center_x
                else:
                    # Negative value - bar extends to the left from center
                    bar_x = center_x - bar_width

                # Draw bar
                Color(*color_rgba)
                Rectangle(pos=(bar_x, y - bar_height/2), size=(bar_width, bar_height))

                # Value label with larger font
                sign = "+" if value >= 0 else ""
                value_text = f"{sign}{value:.1f} kg CO2e"
                if value >= 0:
                    value_x = bar_x + bar_width + 10
                else:
                    value_x = bar_x - 140  # Moved further left for larger text
                draw_text(value_text, value_x, y - 15, 18, (0, 0, 0, 1))  # Increased from 14 to 18

            # Calculate total
            total = sum(val for _, val, _ in all_items)
            y_total = y_start - (len(all_items) * bar_spacing) - 40

            # Total background - centered
            total_bg_width = min(self.width - 40, 600)
            total_bg_x = self.center_x - total_bg_width / 2
            Color(0.9, 0.9, 0.9, 1)
            Rectangle(pos=(total_bg_x, y_total - 40), size=(total_bg_width, 70))

            # Total result - centered with larger fonts
            total_color = (0.1, 0.6, 0.1, 1) if total < 0 else (0.8, 0.1, 0.1, 1)
            status = "GERAS" if total < 0 else "BLOGAS"

            # Center the total text with larger fonts
            result_text = "BENDRAS REZULTATAS:"
            result_x = self.center_x - 150  # Approximate centering
            draw_text(result_text, result_x, y_total - 5, 22, (0, 0, 0, 1))  # Increased from 18 to 22

            total_value_text = f"{total:+.1f} kg CO2e"
            total_value_x = result_x + 220  # Adjusted for larger text
            draw_text(total_value_text, total_value_x, y_total - 5, 22, total_color)  # Increased from 18 to 22

            status_text = f"POVEIKIS APLINKAI: {status}"
            status_x = result_x
            draw_text(status_text, status_x, y_total - 30, 18, total_color)  # Increased from 14 to 18
class RootWidget(ScreenManager):
    """
    Main application container that manages screen transitions.

    Working Principle:
    1. Inherits from Kivy's ScreenManager for multi-screen navigation
    2. Automatically manages MaterialSelectionScreen and CompareScreen
    3. Handles smooth transitions between input and results screens
    4. Provides centralized screen management for the entire application

    Technical Implementation:
    - Uses Kivy's built-in screen management system
    - Screens are defined in KV file and automatically registered
    - Transition animations handled by ScreenManager base class
    - Accessed via app.root.ids.sm for programmatic navigation
    """
    pass


class LCAApp(App):
    """
    Main Kivy application class that initializes and runs the LCA Tool.

    Working Principle:
    1. Inherits from Kivy's App class for application lifecycle management
    2. Specifies KV file for UI layout and styling definitions
    3. Builds and returns the root widget when application starts
    4. Manages application-wide resources and configuration

    Technical Implementation:
    - kv_file property tells Kivy which layout file to load
    - build() method called once during application startup
    - Automatically handles window creation and event loop
    - Provides entry point for the entire application
    """
    #kv_file = 'LCAApp.kv'

    def build(self):
        """
        Construct and return the root widget for the application.

        Working Principle:
        1. Called automatically by Kivy during application startup
        2. Loads the KV file specified in kv_file property
        3. Returns the root widget that becomes the main application window
        4. Kivy handles all subsequent UI rendering and event management

        Technical Details:
        - Builder.load_file() parses KV file and creates widget tree
        - KV file contains all UI layout, styling, and widget definitions
        - Return value becomes the top-level widget for the entire app
        - Method called exactly once during application lifecycle
        """
        return Builder.load_file('LCAApp.kv')


# --- Waste treatment emission factors (GHG Protocol Cat.5) ---

def calc_waste_emissions_cat5(waste_material_mass_kg: float, recycle_rate: float, waste_treatment: str) -> float:
    """
    Calculate waste treatment emissions according to GHG Protocol Scope 3, Category 5.

    Working Principle:
    1. Follows GHG Protocol Category 5 methodology for end-of-life waste treatment
    2. Uses UK DEFRA 2024 emission factors for different treatment methods
    3. For "mixed" treatment, splits waste based on recyclability rate
    4. Only accounts for direct treatment processes (no avoided emissions credits)

    Mathematical Formula:
    For mixed treatment: E_waste = M_recycled × EF_recycling + M_residual × EF_landfill
    Where: M_recycled = M_waste × r, M_residual = M_waste × (1 - r)

    Technical Implementation:
    - recycle_rate clamped to 0.0-1.0 range for safety
    - Mixed treatment splits material based on recyclability
    - Non-mixed treatment applies single emission factor
    - Uses scientifically validated DEFRA emission factors

    Parameters:
    - waste_material_mass_kg: Total waste material mass in kg
    - recycle_rate: Recyclability rate (0.0 to 1.0)
    - waste_treatment: Treatment method string

    Returns:
    - Total CO2e emissions in kg from waste treatment processes
    """
    r = min(1.0, max(0.0, float(recycle_rate)))

    if waste_treatment == "Mišrus (pagal perdirbamumą)":
        # Split waste based on recyclability rate
        recycled_kg = waste_material_mass_kg * r
        residual_kg = waste_material_mass_kg - recycled_kg
        return (Config.WASTE_EF_KG_PER_KG["Perdirbimas"] * recycled_kg +
                Config.WASTE_EF_KG_PER_KG["Sąvartynas"] * residual_kg)
    else:
        # Single treatment method
        ef = Config.WASTE_EF_KG_PER_KG.get(waste_treatment, Config.WASTE_EF_KG_PER_KG["Sąvartynas"])
        return ef * waste_material_mass_kg


if __name__ == "__main__":
    install_dependencies()  # no-op when frozen

    from kivy.core.window import Window
    Window.size = (1800, 1080)

    LCAApp().run()

