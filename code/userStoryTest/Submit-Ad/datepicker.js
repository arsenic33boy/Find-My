'use strict';

(() => {
  const input = $('itemDate');
  const picker = $('picker');
  const monthSelect = $('pickMonth');
  const yearSelect = $('pickYear');
  const weekdays = ['شنبه','یکشنبه','دوشنبه','سه‌شنبه','چهارشنبه','پنجشنبه','جمعه'];
  const {monthLength, monthOffset, toEn} = Validators;
  let today, selected, year, month, cursor;

  $('pickDate').append(icon('calendar'));
  months.forEach((label,i) => monthSelect.add(new Option(label, i+1)));

  function open() {
    if (picker.open) return;
    today = todayJalali();
    selected = Validators.rules.date(input.value, today) ? null : toEn(input.value).split('/').map(Number);
    [year, month, cursor] = selected || today;
    if (yearSelect.options.length !== today[0]) {
      const years = document.createDocumentFragment();
      for (let y=today[0]; y>=1; y--) years.append(new Option(toFa(y), y));
      yearSelect.replaceChildren(years);
    }
    render();
    picker.showModal();
    focusDay();
  }

  function choose(parts) {
    input.value = formatDate(parts);
    input.removeAttribute('aria-invalid');
    input.dispatchEvent(new Event('change', {bubbles:true}));
    picker.close();
  }

  function lastDay() {
    return year===today[0] && month===today[1] ? today[2] : monthLength(year,month);
  }

  function focusDay() {
    $('days').querySelector('[tabindex="0"]').focus({preventScroll:true});
  }

  function render() {
    const maxMonth = year===today[0] ? today[1] : 12;
    month = Math.min(month,maxMonth);
    cursor = Math.min(cursor,lastDay());
    monthSelect.value = month;
    yearSelect.value = year;
    for (const option of monthSelect.options) option.disabled = Number(option.value)>maxMonth;
    $('prevMonth').disabled = year===1 && month===1;
    $('nextMonth').disabled = year===today[0] && month===today[1];
    const offset = monthOffset(year,month);
    const days = document.createDocumentFragment();
    for (let day=1; day<=monthLength(year,month); day++) {
      const parts = [year,month,day];
      const b = button(toFa(day),()=>choose(parts),'');
      if (day===1) b.style.gridColumnStart = offset+1;
      const weekday = (offset+day-1)%7;
      const label = weekdays[weekday]+' '+toFa(day)+' '+months[month-1]+' '+toFa(year);
      b.setAttribute('aria-label',label);
      b.dataset.day = day;
      b.tabIndex = day===cursor ? 0 : -1;
      b.disabled = day>lastDay();
      if (weekday===6) b.classList.add('friday');
      if (today[0]===year && today[1]===month && today[2]===day) b.setAttribute('aria-current','date');
      b.setAttribute('aria-pressed',String(Boolean(selected && selected[0]===year && selected[1]===month && selected[2]===day)));
      if (day===cursor) $('datePreview').textContent = label;
      days.append(b);
    }
    $('days').replaceChildren(days);
  }

  function shiftMonth(delta) {
    if ((delta<0 ? $('prevMonth') : $('nextMonth')).disabled) return false;
    month+=delta;
    if (month===0) {year--;month=12;}
    if (month===13) {year++;month=1;}
    return true;
  }

  $('days').onkeydown = event => {
    const step = {ArrowLeft:1,ArrowRight:-1,ArrowUp:-7,ArrowDown:7}[event.key];
    if (step) {
      let target = cursor + step;
      if (target<1) {
        if (!shiftMonth(-1)) return;
        target += lastDay();
      } else if (target>lastDay()) {
        target -= lastDay();
        if (!shiftMonth(1)) return;
      }
      cursor = target;
    } else if (event.key==='PageUp' || event.key==='PageDown') {
      shiftMonth(event.key==='PageUp' ? -1 : 1);
    } else return;
    event.preventDefault();
    render();
    focusDay();
  };
  $('prevMonth').onclick = ()=>{shiftMonth(-1);render();};
  $('nextMonth').onclick = ()=>{shiftMonth(1);render();};
  monthSelect.onchange = ()=>{month=Number(monthSelect.value);render();};
  yearSelect.onchange = ()=>{year=Number(yearSelect.value);render();};
  $('today').onclick = ()=>choose(todayJalali());
  $('dismissDate').onclick = ()=>picker.close();
  picker.onclick = event => {
    if (event.target!==picker) return;
    const rect = picker.getBoundingClientRect();
    if (event.clientX<rect.left || event.clientX>rect.right ||
        event.clientY<rect.top || event.clientY>rect.bottom) picker.close();
  };
  $('pickDate').onclick = input.onclick = open;
  input.onkeydown = event => {
    if (event.key==='Enter' || event.key==='ArrowDown') {
      event.preventDefault();
      open();
    }
  };
})();
