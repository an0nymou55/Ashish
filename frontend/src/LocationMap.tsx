import React, { useEffect, useRef, useState } from "react";
import {
  MapContainer,
  TileLayer,
  Marker,
  Popup,
  useMap,
  useMapEvents,
} from "react-leaflet";
import "leaflet/dist/leaflet.css";
import L from "leaflet";
import markerIcon2x from "leaflet/dist/images/marker-icon-2x.png";
import markerIcon from "leaflet/dist/images/marker-icon.png";
import markerShadow from "leaflet/dist/images/marker-shadow.png";
import Slider from "rc-slider";
import "rc-slider/assets/index.css";

// Fix Leaflet marker icon issues
delete (L.Icon.Default.prototype as any)._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: markerIcon2x,
  iconUrl: markerIcon,
  shadowUrl: markerShadow,
});

// ----------- Types -----------
export interface Location {
  id?: number;
  name: string;
  latitude?: number;
  longitude?: number;
  display_name?: string;
  address?: string;
  reviews?: {
    id: number;
    rating?: number;
    comment?: string;
    user_name?: string;
  }[];
}

// ----------- SearchBar -----------
const SearchBar: React.FC<{ onSearch: (coords: [number, number], label: string) => void }> = ({ onSearch }) => {
  const [query, setQuery] = useState("");
  const [suggestions, setSuggestions] = useState<any[]>([]);
  const timeoutRef = useRef<NodeJS.Timeout | null>(null);

  useEffect(() => {
    if (!query) {
      setSuggestions([]);
      return;
    }
    if (timeoutRef.current) clearTimeout(timeoutRef.current);

    timeoutRef.current = setTimeout(async () => {
      try {
        const res = await fetch(
          `https://nominatim.openstreetmap.org/search?format=json&q=${encodeURIComponent(query)}`
        );
        const data = await res.json();
        setSuggestions(data.slice(0, 5));
      } catch {
        setSuggestions([]);
      }
    }, 300);
  }, [query]);

  const handleSelect = (item: any) => {
    const coords: [number, number] = [parseFloat(item.lat), parseFloat(item.lon)];
    onSearch(coords, item.display_name);
    setSuggestions([]);
    setQuery(item.display_name);
  };

  return (
    <div style={{ position: "relative", marginBottom: 10 }}>
      <input
        type="text"
        value={query}
        placeholder="Search place..."
        onChange={(e) => setQuery(e.target.value)}
        style={{ width: "100%", padding: "6px 8px" }}
      />
      {suggestions.length > 0 && (
        <ul style={{
          listStyle: "none",
          padding: 0,
          margin: 0,
          border: "1px solid #ccc",
          backgroundColor: "#fff",
          position: "absolute",
          zIndex: 1000,
          width: "100%",
          maxHeight: 150,
          overflowY: "auto"
        }}>
          {suggestions.map((item, index) => (
            <li
              key={index}
              onClick={() => handleSelect(item)}
              style={{ padding: "6px 10px", cursor: "pointer", borderBottom: "1px solid #eee" }}
            >
              {item.display_name}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
};

// ----------- MapClickHandler -----------
const MapClickHandler: React.FC<{ onClick: (coords: [number, number]) => void }> = ({ onClick }) => {
  useMapEvents({
    click(e: L.LeafletMouseEvent) {
      onClick([e.latlng.lat, e.latlng.lng]);
    },
  });
  return null;
};

// ----------- MapFlyTo -----------
const MapFlyTo: React.FC<{ coords: [number, number] }> = ({ coords }) => {
  const map = useMap();
  useEffect(() => {
    map.flyTo(coords, 15);
  }, [coords, map]);
  return null;
};

// ----------- Main LocationMap Component -----------
interface LocationMapProps {
  locations: Location[];
  onSelect?: (loc: Location) => void;
  onMapClick?: (lat: number, lng: number) => void;
}

const LocationMap: React.FC<LocationMapProps> = ({
  locations,
  onSelect,
  onMapClick,
}) => {
  const [markerPosition, setMarkerPosition] = useState<[number, number] | null>(null);
  const [markerInfo, setMarkerInfo] = useState<{ name: string; address: string }>({ name: "", address: "" });
  const [loadingAddress, setLoadingAddress] = useState(false);
  const [mapCenter, setMapCenter] = useState<[number, number]>([-33.8688, 151.2093]); // Default: Sydney

  // When user selects a place via search or click, update marker and map center
  const handleSearch = (coords: [number, number], label: string) => {
    setMarkerPosition(coords);
    setMapCenter(coords);
    setMarkerInfo({ name: label, address: label });
  };

  // Reverse geocode to get place name/address on map click
  const handleReverseGeocode = async (lat: number, lng: number) => {
    setLoadingAddress(true);
    try {
      const res = await fetch(
        `https://nominatim.openstreetmap.org/reverse?format=jsonv2&lat=${lat}&lon=${lng}`,
        { headers: { "User-Agent": "dementia-friendly-places-app" } }
      );
      const data = await res.json();
      const name = data.name || data.display_name || "Selected location";
      const address = data.display_name || "Address not available";
      setMarkerInfo({ name, address });
    } catch (error) {
      console.error("Reverse geocoding error:", error);
      setMarkerInfo({ name: "Selected location", address: "Address not available" });
    } finally {
      setLoadingAddress(false);
    }
  };

  // Called on map click to place marker & fetch address
  const handleMapClick = (lat: number, lng: number) => {
    const coords: [number, number] = [lat, lng];
    setMarkerPosition(coords);
    setMapCenter(coords);
    handleReverseGeocode(lat, lng);
    if (onMapClick) onMapClick(lat, lng);
  };

  return (
    <div style={{ position: "relative" }}>
      <SearchBar onSearch={handleSearch} />

      <MapContainer center={mapCenter} zoom={13} style={{ height: "500px", width: "100%" }}>
        <TileLayer
          attribution='&copy; OpenStreetMap contributors'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />

        <MapClickHandler onClick={(coords) => handleMapClick(coords[0], coords[1])} />
        <MapFlyTo coords={mapCenter} />

        {/* Markers from backend */}
        {locations.map((loc) =>
          loc.latitude !== undefined && loc.longitude !== undefined ? (
            <Marker
              key={loc.id ?? `${loc.latitude}-${loc.longitude}`}
              position={[loc.latitude, loc.longitude]}
              eventHandlers={{
                click: () => onSelect && onSelect(loc),
              }}
            >
              <Popup>
                <strong>{loc.name}</strong>
                <br />
                {loc.address || ""}
              </Popup>
            </Marker>
          ) : null
        )}

        {/* Marker from user click */}
        {markerPosition && (
          <Marker position={markerPosition}>
            <Popup>
              <strong>{markerInfo.name}</strong>
              <br />
              {loadingAddress ? "Loading address..." : markerInfo.address}
              <br />
              <Slider
                min={0}
                max={5}
                step={0.5}
                defaultValue={3}
                marks={{
                  0: "0",
                  1: "1",
                  2: "2",
                  3: "3",
                  4: "4",
                  5: "5",
                }}
                trackStyle={{ backgroundColor: "#1890ff" }}
                handleStyle={{ borderColor: "#1890ff" }}
                style={{ marginTop: 10 }}
                disabled // Disabled slider as it appears unused in UI
              />
            </Popup>
          </Marker>
        )}
      </MapContainer>
    </div>
  );
};

export default LocationMap;
