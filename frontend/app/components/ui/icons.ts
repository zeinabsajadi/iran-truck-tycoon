/** Stroke paths on a 24 unit grid. None points left or right, so none needs mirroring. */
export const icons = {
  home: 'M4 11 12 4l8 7M6 10v10h12V10',
  market: 'M4 8h16l-1 12H5L4 8Zm5 0V6a3 3 0 0 1 6 0v2',
  garage: 'M3 20V9l9-5 9 5v11M7 20v-7h10v7M7 16h10',
  map: 'M9 4 3 6v14l6-2 6 2 6-2V4l-6 2-6-2Zm0 0v14m6-12v14',
  more: 'M5 12h.01M12 12h.01M19 12h.01',
  check: 'm5 12 5 5 9-10',
  warning: 'M12 4 2 20h20L12 4Zm0 6v5m0 3h.01',
  offline:
    'M4 4l16 16M8.500 16a5 5 0 0 1 7 0M5 12a10 10 0 0 1 4-2.500m6 .500a10 10 0 0 1 4 2M12 20h.01',
  clock: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18Zm0 4v5l3 3',
} as const

export type IconName = keyof typeof icons
