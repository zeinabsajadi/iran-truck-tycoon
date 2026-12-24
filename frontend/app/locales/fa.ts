// All user-facing Persian text. Components never hardcode copy.
export default {
  appName: 'ایران تراک تایکون',
  nav: {
    label: 'منوی اصلی',
    home: 'خانه',
    market: 'بازار',
    garage: 'گاراژ',
    map: 'نقشه',
    more: 'بیشتر',
  },
  home: {
    heading: 'گاراژ شما در راه است',
    body: 'بارها، کامیون‌ها و مسیرها در نسخه‌های بعدی فعال می‌شوند.',
  },
  placeholder: {
    market: 'بازار بار و کامیون هنوز باز نشده است.',
    garage: 'گاراژ هنوز خالی است و در نسخه‌های بعدی فعال می‌شود.',
    map: 'نقشهٔ مسیرها هنوز آماده نیست.',
  },
  connection: {
    heading: 'ارتباط با سرور',
    retry: 'بررسی دوباره',
    status: {
      unknown: 'بررسی نشده',
      checking: 'در حال بررسی',
      online: 'متصل',
      degraded: 'سرور در دسترس نیست',
      unreachable: 'ارتباط با سرور برقرار نیست',
      offline: 'اینترنت قطع است',
      misconfigured: 'نشانی سرور تنظیم نشده است',
    },
  },
  state: {
    loading: 'در حال بارگذاری',
    emptyTitle: 'هنوز چیزی اینجا نیست',
    errorTitle: 'انجام نشد',
    retry: 'دوباره امتحان کنید',
  },
  errors: {
    config: 'نشانی سرور برای این نسخه تنظیم نشده است.',
    offline: 'اینترنت قطع است. پس از وصل شدن دوباره امتحان کنید.',
    network: 'به سرور وصل نشدیم. اتصال خود را بررسی کنید.',
    timeout: 'پاسخ سرور طول کشید. دوباره امتحان کنید.',
    http: 'سرور درخواست را انجام نداد.',
    parse: 'پاسخ سرور قابل خواندن نبود.',
    aborted: 'درخواست لغو شد.',
    unexpected: 'خطای پیش‌بینی‌نشده‌ای رخ داد.',
  },
  errorPage: {
    notFound: 'این صفحه پیدا نشد.',
    home: 'بازگشت به خانه',
  },
  currency: 'تومان',
  assets: {
    brandMark: 'نشان بازی',
    homeRoad: 'کامیونی در جاده',
    vehiclePlaceholder: 'جای تصویر کامیون',
    mapPlaceholder: 'جای تصویر نقشه',
  },
}
