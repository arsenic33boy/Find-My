const test = require('node:test');
const assert = require('node:assert/strict');
const { validateListing, rules, toEn, monthLength, monthOffset, todayJalali } = require('../Submit-Ad/validators');

test('Jalali month lengths include leap Esfand', () => {
  assert.equal(monthLength(1403,6),31);
  assert.equal(monthLength(1403,7),30);
  assert.equal(monthLength(1402,12),29);
  assert.equal(monthLength(1403,12),30);
});

test('Calendar columns start on Saturday and agree with Gregorian weekdays', () => {
  for (let year=1990;year<=2035;year++) {
    for (let month=0;month<12;month++) {
      const date = new Date(year,month,15);
      const [y,m,d] = todayJalali(date);
      assert.equal((monthOffset(y,m)+d-1)%7,(date.getDay()+1)%7);
    }
  }
});

// تاریخ «امروز» رو ثابت می‌گیریم تا تست‌ها همیشه نتیجه‌ی یکسان بدن
const TODAY = [1405, 9, 1];

const validListing = {
  title: 'کیف لپ‌تاپ سرمه‌ای',
  desc: 'کیف سرمه‌ای با زیپ قرمز، داخلش یه شارژر بود.',
  category: 'الکترونیکی',
  place: 'ساختمان مرکزی',
  date: '۱۴۰۵/۰۹/۰۱'
};

test('آگهی معتبر بدون خطا قبول می‌شه', () => {
  assert.deepEqual(validateListing(validListing, TODAY), {});
});

test('فرم خالی برای همه‌ی فیلدها خطا می‌ده', () => {
  const errors = validateListing(
    { title: '', desc: '', category: '', place: '', date: '' }, TODAY);
  assert.deepEqual(Object.keys(errors).sort(),
    ['category', 'date', 'desc', 'place', 'title']);
});

test('عنوان کوتاه‌تر از ۵ حرف رد می‌شه', () => {
  assert.notEqual(rules.title('کیف'), '');
});

test('تاریخ بعد از امروز رد می‌شه', () => {
  assert.equal(rules.date('۱۴۰۵/۰۹/۱۰', TODAY), 'تاریخ نمی‌تونه بعد از امروز باشه.');
});

test('فرمت اشتباه تاریخ رد می‌شه', () => {
  assert.notEqual(rules.date('امروز', TODAY), '');
  assert.notEqual(rules.date('1405-09-01', TODAY), '');
});

test('روز ۳۱ برای ماه‌های نیمه‌ی دوم سال نامعتبره', () => {
  assert.equal(rules.date('1405/07/31', TODAY), 'این تاریخ معتبر نیست.');
});

test('ارقام فارسی و انگلیسی هر دو در تاریخ پذیرفته می‌شن', () => {
  assert.equal(rules.date('۱۴۰۵/۰۸/۱۵', TODAY), '');
  assert.equal(rules.date('1405/08/15', TODAY), '');
  assert.equal(toEn('۱۴۰۵'), '1405');
});


for (const [field,min,max] of [['title',5,100],['desc',15,500],['place',2,100]]) {
  test(field + ' validates trimmed limits', () => {
    assert.ok(rules[field](' ' + 'a'.repeat(min-1)));
    assert.equal(rules[field]('a'.repeat(min)), '');
    assert.equal(rules[field]('a'.repeat(max)), '');
    assert.ok(rules[field]('a'.repeat(max+1)));
  });
}
test('Reject unknown categories', () => {
  assert.ok(rules.category('Unsupported'));
  assert.equal(rules.category('Documents'), '');
});
test('Esfand day 30 only in leap years', () => {
  assert.ok(rules.date('1402/12/30',TODAY));
  assert.equal(rules.date('1403/12/30',TODAY),'');
});
