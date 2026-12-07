
  (() => {
    const missing = /^(?:n\/?a|[-–—])?$/i;
    const quantity = /^(?:(?:up to|about|often|from)\s+)*([+\-−]?)\s*[$€¥£]?\s*(\d+(?:,\d{3})*(?:\.\d+)?|\.\d+)(?:\s*(k)\b)?/i;

    function numberValue(text) {
      const match = text.match(quantity);
      if (!match) return null;
      const [, sign, digits, thousands] = match;
      const value = Number(digits.replace(/,/g, '')) * (thousands ? 1000 : 1);
      return sign === '-' || sign === '−' ? -value : value;
    }

    function addColumnResizers(table, headers) {
      const minWidth = 64;
      const maxWidth = 1600;
      const overrides = new Map();
      const group = document.createElement('colgroup');
      const columns = headers.map(() => group.appendChild(document.createElement('col')));
      table.tHead.before(group);

      function clearLayout() {
        table.classList.remove('columns-resized');
        table.style.removeProperty('width');
        columns.forEach(col => col.style.removeProperty('width'));
      }

      function widthAt(column) {
        return Math.round(headers[column].getBoundingClientRect().width);
      }

      function applyWidths() {
        clearLayout();
        if (!overrides.size) return;
        const widths = headers.map((_, column) => overrides.get(column) ?? widthAt(column));
        columns.forEach((col, column) => { col.style.width = widths[column] + 'px'; });
        table.style.width = widths.reduce((total, width) => total + width, 0) + 'px';
        table.classList.add('columns-resized');
      }

      headers.forEach((header, column) => {
        const handle = document.createElement('span');
        handle.className = 'column-resizer';
        handle.tabIndex = 0;
        handle.setAttribute('role', 'separator');
        handle.setAttribute('aria-orientation', 'vertical');
        handle.setAttribute('aria-label', 'Resize ' + header.textContent.trim());
        handle.setAttribute('aria-valuemin', minWidth);
        handle.setAttribute('aria-valuemax', maxWidth);
        const updateValue = () => handle.setAttribute('aria-valuenow', widthAt(column));
        function resize(width) {
          overrides.set(column, Math.min(maxWidth, Math.max(minWidth, width)));
          applyWidths();
          updateValue();
        }
        function reset() {
          overrides.delete(column);
          applyWidths();
          updateValue();
        }
        let drag;
        handle.addEventListener('pointerdown', event => {
          if (!event.isPrimary || event.button !== 0) return;
          event.preventDefault();
          handle.setPointerCapture(event.pointerId);
          drag = { id: event.pointerId, x: event.clientX, width: widthAt(column) };
        });
        handle.addEventListener('pointermove', event => {
          if (event.pointerId !== drag?.id) return;
          const delta = event.clientX - drag.x;
          if (!delta && !drag.moved) return;
          drag.moved = true;
          resize(drag.width + delta);
        });
        handle.addEventListener('lostpointercapture', () => { drag = undefined; });
        handle.addEventListener('dblclick', reset);
        handle.addEventListener('focus', updateValue);
        handle.addEventListener('keydown', event => {
          if (event.key === 'Home') reset();
          else if (event.key === 'ArrowLeft') resize(widthAt(column) - 10);
          else if (event.key === 'ArrowRight') resize(widthAt(column) + 10);
          else return;
          event.preventDefault();
        });
        updateValue();
        header.append(handle);
      });
    }

    for (const table of document.querySelectorAll('table')) {
      if (table.tHead?.rows.length !== 1 || !table.tBodies.length) continue;
      const headers = Array.from(table.tHead.rows[0].cells);
      const bodies = Array.from(table.tBodies);
      const rows = bodies.flatMap(body => Array.from(body.rows));
      if (
        !rows.length ||
        headers.some(cell => cell.tagName !== 'TH' || cell.colSpan !== 1 || cell.rowSpan !== 1) ||
        rows.some(row => row.cells.length !== headers.length ||
          Array.from(row.cells).some(cell => cell.colSpan !== 1 || cell.rowSpan !== 1))
      ) continue;

      let sortedHeader;
      headers.forEach((header, column) => {
        const values = rows.map(row => row.cells[column].textContent.trim()).filter(text => !missing.test(text));
        const numeric = header.classList.contains('num') ||
          (values.length > 0 && values.every(text => numberValue(text) !== null));
        const button = document.createElement('button');
        button.type = 'button';
        button.className = 'sort-button';
        const label = document.createElement('span');
        label.append(...header.childNodes);
        const arrow = document.createElement('span');
        arrow.className = 'sort-arrow';
        arrow.setAttribute('aria-hidden', 'true');
        button.append(label, arrow);
        header.classList.add('sortable');
        header.append(button);

        button.addEventListener('click', () => {
          const ascending = header.getAttribute('aria-sort') !== 'ascending';
          const direction = ascending ? 1 : -1;
          for (const body of bodies) {
            const ranked = Array.from(body.rows, row => {
              const text = row.cells[column].textContent.trim();
              const value = missing.test(text) ? null : numeric ? numberValue(text) : text;
              return { row, value };
            });
            ranked.sort((a, b) => {
              if (a.value === null) return b.value === null ? 0 : 1;
              if (b.value === null) return -1;
              return direction * (numeric ? a.value - b.value : a.value.localeCompare(b.value));
            });
            body.append(...ranked.map(({ row }) => row));
          }
          if (sortedHeader !== header) sortedHeader?.removeAttribute('aria-sort');
          header.setAttribute('aria-sort', ascending ? 'ascending' : 'descending');
          sortedHeader = header;
        });
      });
      addColumnResizers(table, headers);
    }
  })();
