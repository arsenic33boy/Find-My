'use strict';
const categories = {Electronics:'الکترونیکی',Documents:'مدارک',Clothing:'پوشاک',Accessories:'لوازم جانبی',Other:'سایر'};
const months = 'فروردین اردیبهشت خرداد تیر مرداد شهریور مهر آبان آذر دی بهمن اسفند'.split(' ');
const paths = {
  search:'M19 19l-4-4 M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0',
  pin:'M20 10c0 5-8 12-8 12S4 15 4 10a8 8 0 1 1 16 0 M15 10a3 3 0 1 1-6 0 3 3 0 1 1 6 0',
  calendar:'M3 6q0-2 2-2h14q2 0 2 2v13q0 2-2 2H5q-2 0-2-2z M7 2v5m10-5v5M3 10h18',
  user:'M17 7a5 5 0 1 1-10 0 5 5 0 1 1 10 0 M4 22a8 8 0 0 1 16 0',
  logout:'M10 3H4v18h6M8 12h13m-5-5 5 5-5 5',
  done:'M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0 M7 12l3 3 7-7'
};
let rows = [], page = 1, statusFilter = '', managed = false;
const tableView = () => mine || managed;
const size = 6;

function el(tag, text = '', cls = '') {
  const node = document.createElement(tag);
  node.textContent = text;
  node.className = cls;
  return node;
}
function icon(name) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg','svg');
  svg.setAttribute('viewBox','0 0 24 24');
  svg.setAttribute('aria-hidden','true');
  const path = document.createElementNS('http://www.w3.org/2000/svg','path');
  for (const [k,v] of [['stroke','currentColor'],['stroke-width','1.8'],['stroke-linecap','round'],['stroke-linejoin','round'],['fill','none'],['d',paths[name] || '']]) {
    path.setAttribute(k,v);
  }
  svg.append(path);
  return svg;
}
function button(label, handler, cls='light') {
  const node = el('button',label,cls);
  node.onclick = handler;
  return node;
}
function dateLabel(iso) {
  const [y,m,d] = Validators.g2j(...iso.slice(0,10).split('-').map(Number));
  return toFa(d + ' ' + months[m-1] + ' ' + y);
}
function screen(id) {
  document.querySelectorAll('main>section').forEach(section => section.hidden = section.id !== id);
  $('header').hidden = !user;
  $('notice').hidden = true;
  window.scrollTo(0,0);
}
function showLogin() {
  revision++;
  user = null;
  rows = [];
  $('confirm').close();
  $('confirm').querySelector('p').textContent = '';
  for (const id of ['results','content','identity','stats','count','pages']) $(id).replaceChildren();
  for (const id of ['search','create','login']) $(id).reset();
  loginMode(true);
  screen('welcome');
}
function loginMode(login) {
  $('login').hidden = !login;
  $('signupHelp').hidden = login;
  $('signin').setAttribute('aria-pressed',String(login));
  $('signup').setAttribute('aria-pressed',String(!login));
  $('login').querySelector('.error').textContent = '';
}
function showBoard(account) {
  user = account;
  $('login').reset();
  $('identity').replaceChildren(icon('user'),user.name);
  $('mine').textContent = staff() ? 'مدیریت آگهی‌ها' : 'آگهی‌های من';
  selectTab(staff());
}
function selectTab(second) {
  mine = second && !staff();
  managed = second && staff();
  $('all').setAttribute('aria-pressed',String(!second));
  $('mine').setAttribute('aria-pressed',String(second));
  $('eyebrow').hidden = second;
  $('heading').textContent = managed ? 'مدیریت آگهی‌ها' : mine ? 'آگهی‌های من' : 'شاید گمشدت همین‌جاست.';
  $('subtitle').textContent = managed ? 'مرور، پیگیری و مدیریت آگهی‌های دانشگاه' : mine ?
    'آگهی‌های فعالی که گذاشتی رو از اینجا پیگیری کن.' : 'آگهی‌ها رو ببین، پیدا کن یا به صاحبش برسون.';
  $('add').hidden = staff();
  $('staffLabel').hidden = !managed;
  $('panel').classList.toggle('box',second);
  $('results').classList.toggle('table',second);
  $('counts').hidden = $('kind').hidden = $('category').hidden = second;
  $('statuses').hidden = !managed;
  $('search').elements.q.placeholder = managed ? 'جست‌وجوی عنوان یا ایمیل آگهی‌دهنده…' : 'دنبال چی می‌گردی؟ اسم وسیله، مکان یا توضیحات…';
  resetFilters();
  refresh();
}
function resetFilters() {
  $('search').reset();
  $('kind').value = $('category').value = statusFilter = '';
  page = 1;
}
async function refresh() {
  const request = ++revision;
  $('content').replaceChildren();
  screen('board');
  rows = [];
  for (const id of ['stats','pages','count']) $(id).replaceChildren();
  $('results').textContent = 'در حال دریافت آگهی‌ها…';
  try {
    const data = await api(base() + (mine ? '/mine' : ''));
    if (request !== revision) return;
    rows = data.listings;
    if (managed) {
      const active = rows.filter(r => r.status === 'ACTIVE').length;
      for (const [label,total] of [['همه آگهی‌ها',rows.length],['آگهی فعال',active],['بازگردانده‌شده',rows.length-active]]) {
        const stat = el('div',label,'row box');
        stat.append(el('b',toFa(total)));
        $('stats').append(stat);
      }
    }
    render();
  } catch (error) {
    if (request === revision) $('results').replaceChildren(error.message,button('تلاش دوباره',refresh));
  }
}
function render() {
  const term = $('search').elements.q.value.trim().toLowerCase();
  const list = rows.filter(r => {
    if (!tableView() && r.status !== 'ACTIVE') return false;
    if (statusFilter && r.status !== statusFilter) return false;
    if ($('kind').value && r.type !== $('kind').value) return false;
    if ($('category').value && r.category !== $('category').value) return false;
    return [r.title,r.description,r.location,managed ? (r.reporter?.university_email || '') : '']
      .some(v => v.toLowerCase().includes(term));
  });
  for (const b of $('statuses').children) b.setAttribute('aria-pressed',String(b.dataset.status === statusFilter));
  $('count').textContent = toFa(list.length) + ' آگهی در دانشگاه';
  const total = Math.ceil(list.length/size);
  page = Math.max(1,Math.min(page,total));
  const start = (page-1)*size;
  const batch = list.slice(start,start+size);
  $('pages').replaceChildren();
  if (!list.length) {
    const empty = el('div','','empty box');
    const none = !rows.length && mine;
    empty.append(icon('search'),el('h2',none ? 'هنوز آگهی فعالی نداری' : 'آگهی‌ای پیدا نشد'),
      el('p',none ? 'اولین آگهی‌ات رو همین حالا ثبت کن.' : 'عبارت دیگری را امتحان کن یا فیلترها را تغییر بده.'),
      el('small','No matching items found.'));
    if (none) empty.append(button('آگهی جدید',openEditor,''));
    else empty.append(button('نمایش همه آگهی‌ها',()=>{resetFilters();refresh();},''));
    $('results').replaceChildren(empty);
    return;
  }
  $('results').replaceChildren(...(tableView() ? [table(batch)] : batch.map(card)));
  const pager = el('div');
  const go = n => () => {page=n;render();window.scrollTo(0,0);};
  for (let i=1;i<=total;i++) {
    if (i===1 || i===total || Math.abs(i-page)<2) {
      const b = button(toFa(i),go(i),i===page && total>1 ? '' : 'light');
      if (i===page) b.setAttribute('aria-current','page');
      pager.append(b);
    } else if (Math.abs(i-page)===2) pager.append('…');
  }
  $('pages').append(el('small',toFa('نمایش '+(start+1)+' تا '+(start+batch.length)+' از '+list.length+' آگهی')),pager);
}
const typeTag = r => el('span',r.type==='LOST'?'گمشده':'پیداشده','tag '+r.type);
const stateTag = r => el('span',r.status==='ACTIVE'?'فعال':'بازگردانده‌شده','tag '+r.status);
function card(r) {
  const article = el('article');
  const top = el('div','','row');
  top.append(typeTag(r),el('small',categories[r.category]));
  article.append(top,el('h3',r.title));
  for (const [name,value] of [['pin',r.location],['calendar',dateLabel(r.item_date)]]) {
    const line = el('p','','meta');
    line.append(icon(name),value);
    article.append(line);
  }
  const bottom = el('div');
  bottom.append(button('جزئیاتش رو ببین',()=>details(r)));
  article.append(bottom);
  return article;
}
function table(batch) {
  const table = el('table');
  const labels = ['عنوان آگهی','نوع',managed?'آگهی‌دهنده':'محل',managed?'تاریخ ثبت':'تاریخ','وضعیت','عملیات'];
  const head = table.createTHead().insertRow();
  for (const title of labels) head.append(el('th',title));
  const body = table.createTBody();
  for (const r of batch) {
    const tr = body.insertRow();
    const actions = el('div','','actions');
    actions.append(button('مشاهده',()=>details(r),'view'));
    if (r.status==='ACTIVE') actions.append(action(r,false));
    if (managed) actions.append(action(r,true));
    const data = [r.title,typeTag(r),managed?r.reporter.university_email:r.location,
      dateLabel(managed?r.created_at:r.item_date),stateTag(r),actions];
    data.forEach((value,i)=>{
      const td = tr.insertCell();
      if (i===2 || i===3) td.dataset.label = labels[i];
      td.append(value);
    });
  }
  return table;
}
async function details(row) {
  const request = ++revision;
  try {
    const r = staff() ? row : (await api('/listings/'+row.id)).listing;
    if (request!==revision) return;
    const main = el('div','','box');
    const list = el('dl');
    for (const [name,value] of [['دسته‌بندی',categories[r.category]],['محل گزارش',r.location],
      [r.type==='LOST'?'تاریخ گم‌شدن':'تاریخ پیدا شدن',dateLabel(r.item_date)],['تاریخ ثبت آگهی',dateLabel(r.created_at)]]) {
      const line = el('div');
      line.append(el('dt',name),el('dd',value));
      list.append(line);
    }
    main.append(typeTag(r),el('h1',r.title),el('p',r.description),list);
    const contact = el('aside','','box');
    const email = r.reporter.university_email;
    const link = el('a',email);
    link.href='mailto:'+encodeURIComponent(email).replace('%40','@');
    const address = el('div','','address');
    address.append(el('small','ایمیل دانشگاهی'),link);
    const send = el('a','ایمیل بزن','primary');
    send.href = link.href;
    contact.append(stateTag(r),el('h2','با آگهی‌دهنده حرف بزن'),el('p','از طریق ایمیل دانشگاهی هماهنگ کن.'),
      address,send,el('small','برای هماهنگی تحویل از ایمیل دانشگاهی استفاده کن و اطلاعات شخصی رو به دیگران نده.'));
    if (r.status==='ACTIVE' && (staff() || r.reporter_id===user.id)) contact.append(action(r,false));
    if (staff()) contact.append(action(r,true));
    $('content').replaceChildren(main,contact);
    screen('detail');
  } catch (error) {
    if (user) outcome('این آگهی در دسترس نیست',error.message,false);
  }
}
function action(r,remove) {
  return button(remove?'حذف':'بازگرداندن',()=>{
    const dialog = $('confirm');
    const submit = dialog.querySelector('button');
    dialog.querySelector('small').textContent = remove?'حذف آگهی':'تأیید تغییر وضعیت';
    dialog.querySelector('small').className = remove?'red':'';
    dialog.querySelector('h2').textContent = remove?'این آگهی حذف شود؟':'تغییر وضعیت آگهی';
    dialog.querySelector('p').textContent = remove ? 'آگهی «'+r.title+'» از دید همه پنهان می‌شود. این کار برگشت ندارد.' :
      'مطمئنی «'+r.title+'» به صاحبش رسیده؟ این آگهی از فهرست فعال خارج می‌شود.';
    submit.textContent = remove?'حذف آگهی':'تأیید بازگرداندن';
    submit.className = remove?'danger':'';
    dialog.returnValue='';
    dialog.onclose = async ()=>{
      if (dialog.returnValue!=='yes' || !user) return;
      const request = revision;
      try {
        await api(base()+'/'+r.id+(remove?'':'/return'),remove?'DELETE':'PATCH');
        if (user && request===revision) {
          await refresh();
          notify(remove?'آگهی حذف شد.':'بازگشت وسیله ثبت شد.');
        }
      } catch (error) {if (user && request===revision) notify(error.message);}
    };
    dialog.showModal();
  },remove?'danger':'return');
}
function outcome(title,message,success) {
  $('outcome').querySelector('svg')?.remove();
  $('outcome').prepend(icon(success?'done':'search'));
  $('outcome').querySelector('h2').textContent=title;
  $('outcome').querySelector('p').textContent=message;
  screen('outcome');
}
function openEditor() {
  revision++;
  $('create').reset();
  $('create').elements.date.value=formatDate(todayJalali());
  clearErrors();
  screen('editor');
}
function clearErrors() {
  $('create').querySelectorAll('[aria-invalid]').forEach(field=>field.removeAttribute('aria-invalid'));
  $('create').querySelector('.error').textContent='';
}
$('create').onsubmit = async event=>{
  event.preventDefault();
  clearErrors();
  const data = Object.fromEntries(new FormData($('create')));
  const errors = validateListing(data);
  const alert = $('create').querySelector('.error');
  if (Object.keys(errors).length) {
    for (const key of Object.keys(errors)) $('create').elements[key].setAttribute('aria-invalid','true');
    alert.textContent=Object.values(errors).join(' ');
    $('create').querySelector('[aria-invalid]').focus();
    return;
  }
  const button = event.submitter;
  button.disabled=true;
  const request = revision;
  try {
    await api('/listings','POST',data);
    if (request !== revision) return;
    resetFilters();
    outcome('آگهی‌ات منتشر شد','حالا آگهی‌ات تو فهرست آگهی‌های دانشگاه دیده می‌شه.',true);
  } catch(error) {if (user) alert.textContent=error.message;else notify(error.message);}
  finally {button.disabled=false;}
};
$('login').onsubmit = async event=>{
  event.preventDefault();
  const button = event.submitter;
  button.disabled=true;
  try {showBoard((await api('/auth/login','POST',Object.fromEntries(new FormData($('login'))))).user);}
  catch(error) {$('login').querySelector('.error').textContent=error.message;}
  finally {button.disabled=false;}
};
$('logout').onclick = async ()=>{
  try {await api('/auth/logout','POST');showLogin();}
  catch(error) {notify(error.message);}
};
$('signin').onclick=$('backLogin').onclick=()=>loginMode(true);
$('signup').onclick=()=>loginMode(false);
$('wordmark').prepend(icon('search'));
$('logout').prepend(icon('logout'));
$('search').querySelector('button').append(icon('search'));
$('all').onclick=()=>selectTab(false);
$('mine').onclick=()=>selectTab(true);
$('add').onclick=openEditor;
document.querySelectorAll('.back').forEach(b=>b.onclick=refresh);
for (const [id,label] of Object.entries(categories)) {
  $('category').add(new Option(label,id));
  $('create').elements.category.add(new Option(label,id));
}
const filter=()=>{page=1;render();};
$('kind').onchange=$('category').onchange=$('search').oninput=filter;
$('search').onsubmit=event=>{event.preventDefault();refresh();};
for (const b of $('statuses').children) b.onclick=()=>{statusFilter=b.dataset.status;filter();};
api('/auth/me').then(data=>showBoard(data.user)).catch(error=>{
  showLogin();
  if (error.message!=='لطفاً دوباره وارد شوید.') notify(error.message);
});
