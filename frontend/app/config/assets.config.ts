// The only place artwork paths appear. Replace a file, or edit its entry here; components
// refer to keys. Paths are relative to public/.
export const assets = {
  brandMark: { path: 'assets/brand/mark.svg', width: 40, height: 40 },
  homeRoad: { path: 'assets/art/home-road.svg', width: 640, height: 360 },
  vehiclePlaceholder: { path: 'assets/placeholders/vehicle.svg', width: 640, height: 360 },
  mapPlaceholder: { path: 'assets/placeholders/map.svg', width: 640, height: 360 },
} as const

export type AssetKey = keyof typeof assets

export const maxAssetBytes = 150 * 1024
