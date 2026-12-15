
const { validateListing, assertValidListing } = require('../Submit-Ad/validators');

const TODAY = [1405, 9, 1];

const goodListing = {
  title: 'کیف لپ‌تاپ سرمه‌ای',
  desc: 'کیف سرمه‌ای با زیپ قرمز، داخلش یه شارژر بود.',
  category: 'الکترونیکی',
  place: 'ساختمان مرکزی',
  date: '۱۴۰۵/۰۹/۰۱'
};

const badListing = {
  title: 'کیف',
  desc: '',
  category: '',
  place: 'ab',
  date: '۱۴۰۵/۰۹/۱۰'
};

console.log('=== ۱) آگهی معتبر ===');
console.log('خروجی validateListing:', validateListing(goodListing, TODAY));
console.log('(آبجکت خالی یعنی هیچ خطایی نیست)\n');

console.log('=== ۲) آگهی نامعتبر ===');
const errors = validateListing(badListing, TODAY);
console.log(`تعداد خطاها: ${Object.keys(errors).length}`);
for (const [field, message] of Object.entries(errors)) {
  console.log(`  ✗ ${field}: ${message}`);
}

console.log('\n=== ۳) پرتاب خطا با assertValidListing ===');
try {
  assertValidListing(badListing, TODAY);
} catch (err) {
  console.log(`${err.name}: ${err.message}`);
  console.log('فیلدهای ایراددار:', Object.keys(err.fields).join(', '));
}
