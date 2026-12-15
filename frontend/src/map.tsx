import { catalogLabel } from "./catalogLabels";
import { useEffect, useLayoutEffect, useState } from "react";
import {
  MapContainer,
  TileLayer,
  CircleMarker,
  Popup,
  useMapEvents,
} from "react-leaflet";
import "leaflet/dist/leaflet.css";
import { useT } from "./i18n";
export type Point = [number, number];
function Focus({
  point,
  select,
  markets,
}: {
  point?: Point;
  select?: (p: Point) => void;
  markets: any[];
}) {
  const map = useMapEvents({
    keydown: (e) => {
      if (
        e.originalEvent.key === "Enter" &&
        e.originalEvent.target === map.getContainer()
      ) {
        e.originalEvent.preventDefault();
        const c = map.getCenter();
        select?.([c.lat, c.lng]);
      }
    },
    click: (e) => select?.([e.latlng.lat, e.latlng.lng]),
  });
  useLayoutEffect(() => {
    const el = map.getContainer();
    const ro = new ResizeObserver(() => {
      if (el.isConnected && el.clientWidth)
        map.invalidateSize({ animate: false });
    });
    ro.observe(el);
    return () => ro.disconnect();
  }, [map]);
  useEffect(() => {
    if (point) {
      const pts = [
        point,
        ...markets
          .filter((m) => m.pin && m.road_distance_km != null)
          .map((m) => m.pin),
      ];
      if (pts.length > 1)
        map.fitBounds(pts, { padding: [35, 35], maxZoom: 12, animate: false });
      else map.setView(point, Math.max(map.getZoom(), 14), { animate: false });
    }
  }, [point?.[0], point?.[1], markets.length]);
  return null;
}
export function FarmMap({
  point,
  select,
  markets = [],
  best,
}: {
  point?: Point;
  select?: (p: Point) => void;
  markets?: any[];
  best?: string;
}) {
  const t = useT();
  const [offline, failed] = useState(false);
  return (
    <>
      <MapContainer
        zoomAnimation={false}
        center={[14.7, 76]}
        zoom={6}
        scrollWheelZoom={false}
        style={{ height: 305, borderRadius: 14, zIndex: 0 }}
      >
        <TileLayer
          eventHandlers={{
            tileerror: () => failed(true),
            tileload: () => failed(false),
          }}
          url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        />
        <Focus {...{ point, select, markets }} />
        {markets
          .filter((m) => m.pin)
          .map((m) => (
            <CircleMarker
              key={m.mandi_name + m.district}
              center={m.pin}
              radius={9}
              pathOptions={{
                color: "white",
                fillOpacity: 1,
                fillColor:
                  m.mandi_name === best
                    ? "#dc7900"
                    : m.road_distance_km != null
                      ? "#167150"
                      : "#65706a",
              }}
            >
              <Popup>
                {m.mandi_name} · {catalogLabel(t, m.district)}
                <br />
                {m.road_distance_km != null
                  ? t("distance") + " · " + m.road_distance_km + " " + t("km")
                  : t("Road distance unavailable", "ರಸ್ತೆ ದೂರ ಲಭ್ಯವಿಲ್ಲ")}
              </Popup>
            </CircleMarker>
          ))}
        {point && (
          <CircleMarker
            center={point}
            radius={7}
            pathOptions={{
              color: "white",
              fillOpacity: 1,
              fillColor: "#255ed7",
            }}
          >
            <Popup>{t("Farm location", "ಹೊಲದ ಸ್ಥಳ")}</Popup>
          </CircleMarker>
        )}
      </MapContainer>
      {offline && (
        <p className="warn">
          {t(
            "Map unavailable. Use village search or GPS.",
            "ನಕ್ಷೆ ಲಭ್ಯವಿಲ್ಲ. ಗ್ರಾಮ ಹುಡುಕಿ ಅಥವಾ GPS ಬಳಸಿ.",
          )}
        </p>
      )}
    </>
  );
}
