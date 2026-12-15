(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.Validators = factory();
})(typeof self !== 'undefined' ? self : this, function () {


  const toEn = s => String(s)
    .replace(/[۰-۹]/g, d => '۰۱۲۳۴۵۶۷۸۹'.indexOf(d))
    .replace(/[٠-٩]/g, d => '٠١٢٣٤٥٦٧٨٩'.indexOf(d));
  const toFa = s => String(s).replace(/\d/g, d => '۰۱۲۳۴۵۶۷۸۹'[d]);


  function g2j(gy, gm, gd) {
    const g_d_m = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334];
    const gy2 = gm > 2 ? gy + 1 : gy;
    let days = 355666 + 365 * gy + Math.floor((gy2 + 3) / 4) - Math.floor((gy2 + 99) / 100)
      + Math.floor((gy2 + 399) / 400) + gd + g_d_m[gm - 1];
    let jy = -1595 + 33 * Math.floor(days / 12053);
    days %= 12053;
    jy += 4 * Math.floor(days / 1461);
    days %= 1461;
    if (days > 365) { jy += Math.floor((days - 1) / 365); days = (days - 1) % 365; }
    const jm = days < 186 ? 1 + Math.floor(days / 31) : 7 + Math.floor((days - 186) / 30);
    const jd = 1 + (days < 186 ? days % 31 : (days - 186) % 30);
    return [jy, jm, jd];
  }

  const todayJalali = (now = new Date()) =>
    g2j(now.getFullYear(), now.getMonth() + 1, now.getDate());


  // Match the server's 33-year Jalali cycle. Only differences between years matter.
  const yearStart = y => 365*y + Math.floor((y+1595)/33)*8 + Math.floor(((y+1595)%33+3)/4);
  function monthLength(y, m) {
    if (m <= 6) return 31;
    if (m <= 11) return 30;
    return yearStart(y+1) - yearStart(y) - 336;
  }
  function monthOffset(y, m) {
    // Saturday is column 0. Farvardin 1, 1404 was Friday.
    const days = yearStart(y) - yearStart(1404) + 30*(m-1) + Math.min(m-1,6);
    return ((days + 6) % 7 + 7) % 7;
  }
  const length = value => Array.from(String(value || '').trim()).length;
  const categories = ['Electronics','Documents','Clothing','Accessories','Other',
    'الکترونیکی','مدارک','پوشاک','لوازم جانبی','سایر'];
  const rules = {
    title: v => length(v) >= 5 && length(v) <= 100 ? '' : 'عنوان باید بین ۵ و ۱۰۰ حرف باشد.',
    desc: v => length(v) >= 15 && length(v) <= 500 ? '' : 'توضیحات باید بین ۱۵ و ۵۰۰ حرف باشد.',
    category: v => categories.includes(v) ? '' : 'دسته‌بندی معتبر انتخاب کنید.',
    type: v => ['LOST', 'FOUND'].includes(String(v || '').trim().toUpperCase()) ? '' : 'نوع آگهی (گمشده یا پیداشده) را انتخاب کنید.',
    place: v => length(v) >= 2 && length(v) <= 100 ? '' : 'محل باید بین ۲ و ۱۰۰ حرف باشد.',
    date: (v, today = todayJalali()) => {
      const m = toEn(String(v || '').trim()).match(/^(\d{4})\/(\d{1,2})\/(\d{1,2})$/);
      if (!m) return 'تاریخ رو به شکل ۱۴۰۵/۰۹/۰۱ بنویس.';
      const [y, mo, d] = m.slice(1).map(Number);
      if (!y || mo < 1 || mo > 12 || d < 1 || d > monthLength(y,mo)) return 'این تاریخ معتبر نیست.';
      const a = y * 10000 + mo * 100 + d;
      const t = today[0] * 10000 + today[1] * 100 + today[2];
      return a > t ? 'تاریخ نمی‌تونه بعد از امروز باشه.' : '';
    }
  };



  function validateListing(data, today = todayJalali()) {
    const errors = {};
    for (const name of Object.keys(rules)) {
      const msg = rules[name](data[name], today);
      if (msg) errors[name] = msg;
    }
    return errors;
  }

  // اگه آگهی نامعتبر باشه خطا پرتاب می‌کنه؛ اگه معتبر باشه خود آگهی رو برمی‌گردونه
  function assertValidListing(data, today = todayJalali()) {
    const errors = validateListing(data, today);
    if (Object.keys(errors).length > 0) {
      const err = new Error('آگهی نامعتبر است');
      err.name = 'ValidationError';
      err.fields = errors;
      throw err;
    }
    return data;
  }

  return {
    toEn,
    toFa,
    g2j,
    todayJalali,
    monthLength,
    monthOffset,
    rules,
    validateListing,
    assertValidListing
  };
});
