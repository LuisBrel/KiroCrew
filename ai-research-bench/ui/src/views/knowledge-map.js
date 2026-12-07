/* A local, navigable projection of Harkness's typed evidence graph. */
;(() => {
  if (customElements.get('harkness-knowledge-map')) return
  const svgNS = 'http://www.w3.org/2000/svg'
  const tones = {
    Study: '#ceb4ff',
    Entity: '#90d9ca',
    Reference: '#a4cafa',
    Evidence: '#edc58b',
    Imported: '#edafce',
  }
  function element(tag, text, cls) {
    const node = document.createElement(tag)
    if (text !== undefined) node.textContent = text
    if (cls) node.className = cls
    return node
  }
  function svg(tag, attrs, value) {
    const e = document.createElementNS(svgNS, tag)
    for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, String(v))
    if (value !== undefined) e.textContent = value
    return e
  }
  function button(label, fn, title) {
    const b = element('button', label)
    b.type = 'button'
    b.onclick = fn
    if (title) b.title = title
    return b
  }
  function shorten(value, n) {
    const chars = Array.from(value)
    return chars.length > n ? chars.slice(0, n - 1).join('') + '…' : value
  }
  function titleLines(text, width) {
    const chunks = []
    let line = ''
    for (const word of text.split(/\s+/)) {
      if (line && (line + ' ' + word).length > width) {
        chunks.push(line)
        line = ''
      }
      line = line ? line + ' ' + word : word
    }
    if (line) chunks.push(line)
    if (chunks.length > 2) chunks[1] = shorten(chunks.slice(1).join(' '), width)
    return chunks.slice(0, 2).map((s) => shorten(s, width))
  }
  const styles = `
    :host{display:block;color:#ede8f3;color-scheme:dark;font:14px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}
    *{box-sizing:border-box}.frame{border:1px solid #494052;border-radius:14px;overflow:hidden;background:#17141e}
    header{display:flex;align-items:center;gap:12px;flex-wrap:wrap;padding:16px 18px;border-bottom:1px solid #393241}
    h2{margin:0 auto 0 0;font:500 27px/1.15 Georgia,serif;letter-spacing:-.03em}
    .search{position:relative;min-width:170px;width:clamp(170px,35%,350px)}
    input,button{font:inherit;color:inherit}input{width:100%;border:1px solid #554b60;border-radius:7px;background:#211c29;padding:7px 10px}
    button{border:1px solid #494051;background:#211d28;border-radius:6px;padding:5px 9px;cursor:pointer}
    button:hover{border-color:#b8a0d4;background:#332a3f}button:disabled{opacity:.42;cursor:default}
    button:focus-visible,input:focus-visible{outline:2px solid #dfb9ff;outline-offset:2px}
    button[aria-pressed=true]{background:#4b365f;color:#f2ddff;border-color:#805a9e}
    .results{position:absolute;top:100%;left:0;min-width:100%;width:min(310px,80vw);max-height:250px;overflow:auto;z-index:3;display:grid;background:#241e2e;border-radius:6px;box-shadow:0 12px 25px #07050c99}
    .results:empty{display:none}.results button{text-align:left;border:0;border-bottom:1px solid #393242;border-radius:0;padding:8px 10px}.results small{display:block}
    .bar,.legend,.pages{display:flex;align-items:center;flex-wrap:wrap;gap:7px;padding:8px 14px}
    .bar{border-bottom:1px solid #312936;background:#1f1a26}.bar .hops{display:flex;gap:3px;margin-left:auto}
    .body{display:grid;grid-template-columns:minmax(0,1fr) minmax(190px,24%)}.board{min-width:0;background:#141119}
    .plot{overflow:auto;background:radial-gradient(ellipse at 30% 45%,#2d213a88,transparent 65%),radial-gradient(#473b50 0.75px,transparent 1px);background-size:auto,16px 16px}
    .plot svg{display:block;width:100%;min-width:0;min-height:240px;max-height:60vh}
    .inspector{padding:16px 14px;border-left:1px solid #393241;max-height:62vh;overflow:auto}
    h3{margin:3px 0 9px;font:500 20px/1.2 Georgia,serif;overflow-wrap:anywhere}
    h4{margin:18px 0 5px;font-size:12px;font-weight:600;line-height:1.4}.detail{font-size:12px;white-space:pre-line;overflow-wrap:anywhere;color:#cbc2d3}
    small,.count,.legend,.pages{color:#b4a9bf;font-size:12px}.pages{min-height:30px}
    .legend{border-top:1px solid #332a3b;gap:6px 13px}.kind{font-weight:600;font-size:11px;letter-spacing:.045em}
    .legend span{white-space:nowrap}.linkList{display:grid;gap:4px}.linkList button{text-align:left;font-size:12px}.linkList small{display:block;font-size:10px}
    .node{cursor:pointer;outline:none}.node:focus rect,.node:hover rect{stroke:#f3e3ff;stroke-width:2}.node text{pointer-events:none}
    .pages strong{color:#e5dce9}.limited{padding:6px 14px;color:#edc58b;font-size:12px}
    @container (max-width:740px){.body{grid-template-columns:1fr}.inspector{max-height:min(390px,56vh);border-left:0;border-top:1px solid #393241}.plot svg{max-height:50vh}}
    .edge{cursor:pointer;outline:none}.edge .hit{fill:none;stroke:transparent;stroke-width:18;vector-effect:non-scaling-stroke;pointer-events:stroke}
    .edge:focus .stroke,.edge:hover .stroke,.edge[aria-pressed=true] .stroke{stroke:#ead3ff;stroke-width:2.5;stroke-opacity:1}.edge:focus text,.edge:hover text{fill:white}
    .edgeDetail{display:grid;gap:6px;margin:12px 0}.edgeDetail p{margin:0;color:#ddd2e7}.edgeDetail small{display:block;color:#b9adc4}
    .neighbor-pages{display:flex;align-items:center;justify-content:space-between;gap:4px;flex-wrap:wrap;margin:2px 0 7px}.neighbor-pages span{font-size:12px;color:#d4c6df}.neighbor-pages .controls{display:flex;gap:3px}.neighbor-pages button{padding:3px 6px;font-size:12px}.pages[hidden]{display:none}
    .linkList .relation{margin-top:3px;color:#c5b8d0}.linkList .direction{color:#e2c7fa}
    .wrap{container-type:inline-size}
    @media(prefers-reduced-motion:no-preference){.node{animation:appear .14s ease-out}@keyframes appear{from{opacity:.88}to{opacity:1}}}
  `
  class KnowledgeMap extends HTMLElement {
    constructor() {
      super()
      this.attachShadow({ mode: 'open' })
      this.depth = 1
      this.page = 0
      this.trail = []
      const style = element('style', styles),
        wrap = element('div', undefined, 'wrap'),
        frame = element('div', undefined, 'frame')
      this.shadowRoot.append(style, wrap)
      wrap.append(frame)
      const head = element('header')
      head.append(element('h2', 'Knowledge graph'))
      const searchWrap = element('div', undefined, 'search')
      this.search = element('input')
      this.search.type = 'search'
      this.search.placeholder = 'Find a node or alias…'
      this.search.setAttribute('aria-label', 'Find a node or alias')
      this.results = element('div', undefined, 'results')
      this.results.setAttribute('aria-label', 'Search results')
      searchWrap.append(this.search, this.results)
      head.append(searchWrap)
      this.search.oninput = () => this.showResults()
      this.search.onkeydown = (e) => {
        if (e.key === 'ArrowDown') {
          this.results.querySelector('button')?.focus()
          e.preventDefault()
        }
        if (e.key === 'Enter') {
          this.results.querySelector('button')?.click()
          e.preventDefault()
        }
        if (e.key === 'Escape' && this.search.value) {
          this.clearSearch()
          e.preventDefault()
          e.stopPropagation()
        }
      }
      this.results.onkeydown = (e) => {
        const buttons = [...this.results.querySelectorAll('button')],
          i = buttons.indexOf(this.shadowRoot.activeElement)
        if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
          buttons[
            Math.min(
              buttons.length - 1,
              Math.max(0, i + (e.key === 'ArrowDown' ? 1 : -1)),
            )
          ]?.focus()
          e.preventDefault()
        }
        if (e.key === 'Escape') {
          this.clearSearch()
          this.search.focus()
          e.preventDefault()
          e.stopPropagation()
        }
      }
      this.bar = element('div', undefined, 'bar')
      const body = element('div', undefined, 'body'),
        board = element('div', undefined, 'board')
      this.plot = element('div', undefined, 'plot')
      this.pages = element('div', undefined, 'pages')
      this.reader = element('aside', undefined, 'inspector')
      this.reader.setAttribute('aria-label', 'Selected node and connections')
      this.legend = element('div', undefined, 'legend')
      this.notice = element('div', undefined, 'limited')
      board.append(this.plot, this.pages)
      body.append(board, this.reader)
      frame.append(head, this.bar, body, this.legend, this.notice)
    }
    connectedCallback() {
      this.resize = new ResizeObserver((entries) => {
        const compact = entries[0].contentRect.width < 550
        if (compact !== this.compact) {
          this.compact = compact
          this.draw()
        }
      })
      this.resize.observe(this)
    }
    disconnectedCallback() {
      this.resize?.disconnect()
    }
    set model(data) {
      if (!data || !Array.isArray(data.nodes) || !Array.isArray(data.edges))
        return
      this.data = data
      this.trail = []
      this.page = 0
      this.depth = 1
      this.focusIndex = data.focus ?? 0
      this.adj = data.nodes.map(() => [])
      this.edgeCount = 0
      for (const row of data.edges) {
        if (
          !Array.isArray(row) ||
          !Number.isInteger(row[0]) ||
          !Number.isInteger(row[1]) ||
          !this.adj[row[0]] ||
          !this.adj[row[1]]
        )
          continue
        this.adj[row[0]].push(row)
        if (row[0] !== row[1]) this.adj[row[1]].push(row)
        this.edgeCount++
      }
      this.clearSearch()
      this.draw()
    }
    clearSearch() {
      this.search.value = ''
      this.results.replaceChildren()
    }
    showResults() {
      const term = this.search.value.trim().toLocaleLowerCase()
      this.results.replaceChildren()
      if (!term || !this.data) return
      const matches = this.data.nodes
        .map((n, i) => ({
          n,
          i,
          values: [n.name, n.id, ...n.aliases].map((v) =>
            v.toLocaleLowerCase(),
          ),
        }))
        .filter((row) => row.values.some((v) => v.includes(term)))
        .sort(
          (a, b) =>
            Number(b.values.includes(term)) - Number(a.values.includes(term)),
        )
      for (const { n, i } of matches.slice(0, 25)) {
        const b = button(n.name, () => {
          this.go(i)
          this.search.focus()
        })
        b.append(element('small', n.kind))
        this.results.append(b)
      }
      if (!matches.length)
        this.results.append(element('small', 'No matching node in this map.'))
    }
    go(id) {
      if (!this.data.nodes[id]) return
      if (id !== this.focusIndex) {
        this.trail.push(this.focusIndex)
        this.focusIndex = id
      }
      this.page = 0
      this.clearSearch()
      this.draw()
    }
    neighbors(id) {
      const ids = new Map()
      for (const edge of this.adj[id] ?? []) {
        const other = edge[0] === id ? edge[1] : edge[0]
        if (!ids.has(other)) ids.set(other, [])
        ids.get(other).push(edge)
      }
      return [...ids.entries()]
    }
    inspectEdges(edges, control) {
      const nodes = this.data.nodes
      this.plot
        .querySelectorAll('.edge')
        .forEach((item) =>
          item.setAttribute('aria-pressed', String(item === control)),
        )
      const reader = this.reader
      reader.replaceChildren(element('span', 'Relationship', 'kind'))
      const [from, to] = edges[0]
      const heading = element(
        'h3',
        nodes[from].name + (edges[0][4] ? ' ↔ ' : ' → ') + nodes[to].name,
      )
      reader.append(heading)
      const details = element('div', undefined, 'edgeDetail')
      for (const [origin, target, verb, source, mutual] of edges) {
        const sentence = element(
          'p',
          nodes[origin].name + ' ' + verb + ' ' + nodes[target].name,
        )
        sentence.append(
          element('small', (mutual ? 'Both directions · ' : '') + source),
        )
        details.append(sentence)
      }
      reader.append(details)
      const actions = element('div', undefined, 'linkList')
      for (const index of new Set([from, to]))
        actions.append(
          button('Open ' + nodes[index].name, () => this.go(index)),
        )
      actions.append(
        button('Return to selected node', () => {
          this.draw()
          this.plot
            .querySelector('[data-pair="' + from + '-' + to + '"]')
            ?.focus()
        }),
      )
      reader.append(actions)
      reader.scrollTop = 0
      if (this.compact) reader.scrollIntoView({ block: 'nearest' })
    }
    draw() {
      if (!this.data) return
      const { nodes } = this.data,
        n = nodes[this.focusIndex]
      this.plot.replaceChildren()
      this.reader.replaceChildren()
      this.bar.replaceChildren()
      this.legend.replaceChildren()
      this.pages.replaceChildren()
      this.notice.hidden = true
      if (!n) {
        this.plot.append(element('p', 'No nodes available.'))
        return
      }
      const back = button('← Back', () => {
        if (this.trail.length) {
          this.focusIndex = this.trail.pop()
          this.page = 0
          this.draw()
        }
      })
      back.disabled = !this.trail.length
      const neighbors = this.neighbors(this.focusIndex)
      const counter = element(
        'span',
        neighbors.length +
          ' connected ' +
          (neighbors.length === 1 ? 'node' : 'nodes'),
        'count',
      )
      this.bar.append(back, counter)
      const hops = element('div', undefined, 'hops')
      for (const k of [1, 2]) {
        const b = button(k + ' ' + (k === 1 ? 'hop' : 'hops'), () => {
          this.depth = k
          this.draw()
        })
        b.setAttribute('aria-pressed', String(k === this.depth))
        hops.append(b)
      }
      this.bar.append(hops)
      const pageSize = 4,
        shown = neighbors.slice(
          this.page * pageSize,
          (this.page + 1) * pageSize,
        )
      const narrow = this.compact
      const height = narrow
        ? Math.max(170, shown.length * 84 + 128)
        : Math.max(230, shown.length * 90 + 48)
      const width = narrow ? 380 : this.depth === 1 ? 700 : 930,
        cardWidth = narrow ? 151 : this.depth === 1 ? 211 : 181
      const diagram = svg('svg', {
        viewBox: `0 0 ${width} ${height}`,
        role: 'group',
        'aria-label': 'Directed connections for ' + n.name,
      })
      const defs = svg('defs', {}),
        marker = svg('marker', {
          id: 'head',
          viewBox: '0 0 8 8',
          refX: '7',
          refY: '4',
          markerWidth: '6',
          markerHeight: '6',
          orient: 'auto-start-reverse',
        })
      marker.append(
        svg('path', {
          d: 'M 0 0 L 8 4 L 0 8',
          fill: 'none',
          stroke: '#cab3de',
          'stroke-width': '1.4',
        }),
      )
      defs.append(marker)
      diagram.append(defs)
      const positions = new Map([
          [
            this.focusIndex,
            { x: narrow ? 20 : 22, y: narrow ? 12 : height / 2 - 29 },
          ],
        ]),
        selectedEdges = new Set()
      shown.forEach(([id, edges], i) => {
        if (id !== this.focusIndex)
          positions.set(id, {
            x: narrow
              ? this.depth === 1
                ? 195
                : 37
              : this.depth === 1
                ? width - cardWidth - 22
                : 365,
            y: narrow ? 116 + 84 * i : 18 + 90 * i,
          })
        edges.forEach((e) => selectedEdges.add(e))
      })
      if (this.depth === 2) {
        const direct = new Set(neighbors.map(([index]) => index))
        shown.forEach(([id], i) => {
          const candidates = this.neighbors(id).filter(
            ([child]) => !positions.has(child) && !direct.has(child),
          )
          if (candidates.length) {
            const [child, edges] = candidates[0]
            positions.set(child, {
              x: width - cardWidth - (narrow ? 8 : 22),
              y: narrow ? 116 + i * 84 : 18 + i * 90,
            })
            edges.forEach((e) => selectedEdges.add(e))
          }
        })
      }
      // Include cross-links and cycles among the displayed nodes.
      for (const id of positions.keys())
        for (const edge of this.adj[id]) {
          if (positions.has(edge[0]) && positions.has(edge[1]))
            selectedEdges.add(edge)
        }
      const pairs = new Map()
      for (const e of selectedEdges) {
        const key = e[0] + ':' + e[1]
        if (!pairs.has(key)) pairs.set(key, [])
        pairs.get(key).push(e)
      }
      const cards = svg('g', {}),
        paths = svg('g', {})
      for (const edges of pairs.values()) {
        const [from, to, relation, source, mutual] = edges[0],
          a = positions.get(from),
          b = positions.get(to)
        const reverse = a.x > b.x
        let d, lx, ly
        if (from === to) {
          const x = a.x + cardWidth * 0.7
          const above = a.y >= 34
          const y = above ? a.y : a.y + 58
          const controlY = y + (above ? -32 : 32)
          d = `M ${x - 32} ${y} C ${x - 44} ${controlY} ${x + 24} ${controlY} ${x} ${y}`
          lx = x - 11
          ly = y + (above ? -18 : 20)
        } else if (
          narrow &&
          (from === this.focusIndex || to === this.focusIndex)
        ) {
          const root = positions.get(this.focusIndex),
            tgt = from === this.focusIndex ? b : a,
            rx = root.x + 17,
            ry = root.y + 58,
            tx = tgt.x,
            ty = tgt.y + 29,
            spine = 10
          const forward = `M ${rx} ${ry} Q ${rx} ${ry + 9} ${spine} ${ry + 14} L ${spine} ${ty - 8} Q ${spine} ${ty} ${spine + 8} ${ty} L ${tx} ${ty}`
          const backward = `M ${tx} ${ty} L ${spine + 8} ${ty} Q ${spine} ${ty} ${spine} ${ty - 8} L ${spine} ${ry + 14} Q ${rx} ${ry + 9} ${rx} ${ry}`
          d = from === this.focusIndex ? forward : backward
          if (this.depth === 1) {
            lx = (spine + tx) / 2
            ly = ty - 5
          }
        } else if (a.x === b.x) {
          const x = a.x + cardWidth,
            y = a.y + 29,
            by = b.y + 29
          d = `M ${x} ${y} C ${x + 18} ${y} ${x + 18} ${by} ${x} ${by}`
        } else {
          const x = a.x + (reverse ? 0 : cardWidth),
            y = a.y + 29,
            bx = b.x + (reverse ? cardWidth : 0),
            by = b.y + 29
          const mid = (x + bx) / 2
          d = `M ${x} ${y} C ${mid} ${y} ${mid} ${by} ${bx} ${by}`
          lx = reverse ? x + (bx - x) * 0.28 : x + (bx - x) * 0.72
          ly = reverse ? y + (by - y) * 0.19 - 5 : y + (by - y) * 0.81 - 5
        }
        const path = svg('path', {
          d,
          fill: 'none',
          stroke: '#b49ac7',
          'stroke-opacity': '.75',
          'stroke-width': '1.5',
          'marker-end': 'url(#head)',
        })
        if (mutual) {
          path.setAttribute('marker-start', 'url(#head)')
          path.setAttribute('stroke-dasharray', '4 3')
        }
        path.append(
          svg(
            'title',
            {},
            nodes[from].name +
              ' ' +
              relation +
              ' ' +
              nodes[to].name +
              ' · ' +
              source,
          ),
        )
        const edgeControl = svg('g', {
          class: 'edge',
          role: 'button',
          tabindex: '0',
          'aria-pressed': 'false',
          'data-pair': from + '-' + to,
          'aria-label':
            'Inspect relationship: ' +
            nodes[from].name +
            ' ' +
            relation +
            ' ' +
            nodes[to].name,
        })
        path.setAttribute('class', 'stroke')
        edgeControl.append(path, svg('path', { class: 'hit', d }))
        edgeControl.onclick = () => this.inspectEdges(edges, edgeControl)
        edgeControl.onkeydown = (e) => {
          if (e.key === ' ' || e.key === 'Enter') {
            e.preventDefault()
            this.inspectEdges(edges, edgeControl)
            this.reader.querySelector('button')?.focus()
          }
        }
        paths.append(edgeControl)
        if (lx !== undefined && (!narrow || this.depth === 1)) {
          const label =
            shorten(relation, this.depth === 1 ? 23 : 15) +
            (edges.length > 1 ? ' +' + (edges.length - 1) : '')
          edgeControl.append(
            svg(
              'text',
              {
                x: lx,
                y: ly,
                'text-anchor': 'middle',
                fill: '#d3c4dd',
                'font-size': '10',
                stroke: '#17131d',
                'stroke-width': '4',
                'paint-order': 'stroke',
                'stroke-linejoin': 'round',
              },
              label,
            ),
          )
        }
      }
      for (const [id, p] of positions) {
        const node = nodes[id],
          color = tones[node.kind] || '#b7afbf',
          focus = id === this.focusIndex
        const g = svg('g', {
          class: 'node',
          role: 'button',
          tabindex: '0',
          'aria-label': node.kind + ' · ' + node.name,
          transform: `translate(${p.x} ${p.y})`,
        })
        g.append(
          svg('title', {}, node.name),
          svg('rect', {
            width: cardWidth,
            height: 58,
            rx: 9,
            fill: focus ? '#392a46' : '#241f2b',
            stroke: focus ? '#d9b8ff' : '#66596f',
            'stroke-width': focus ? 2 : 1,
          }),
          svg('circle', { cx: 13, cy: 14, r: 3.3, fill: color }),
          svg(
            'text',
            {
              x: 22,
              y: 18,
              fill: color,
              'font-size': '10',
              'font-weight': '600',
            },
            node.kind + (focus ? ' · SELECTED' : ''),
          ),
        )
        titleLines(
          node.name,
          narrow ? 19 : cardWidth === 211 ? 27 : 23,
        ).forEach((line, i) =>
          g.append(
            svg(
              'text',
              {
                x: 11,
                y: 36 + 14 * i,
                fill: '#f2edf5',
                'font-size': '13',
                'font-weight': focus ? '650' : '500',
              },
              line,
            ),
          ),
        )
        g.onclick = () => this.go(id)
        g.onkeydown = (e) => {
          if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault()
            this.go(id)
            this.search.focus()
          }
        }
        cards.append(g)
      }
      diagram.append(paths, cards)
      this.plot.append(diagram)
      if (this.depth === 2)
        this.pages.append(
          element(
            'small',
            'One further neighbor per visible branch. Select a node to explore all its connections.',
          ),
        )
      this.pages.hidden = !this.pages.childElementCount
      const kind = element('span', n.kind, 'kind')
      kind.style.color = tones[n.kind] || '#cbbdd5'
      this.reader.append(kind, element('h3', n.name))
      if (n.aliases.length)
        this.reader.append(
          element('small', 'Also known as ' + n.aliases.join(', ')),
        )
      this.reader.append(
        element(
          'p',
          n.detail
            .split('\n')
            .filter(
              (line) =>
                !n.aliases.length ||
                line !== 'Also known as ' + n.aliases.join(', '),
            )
            .join('\n') + (n.detail_truncated ? '…' : ''),
          'detail',
        ),
      )
      const list = element('div', undefined, 'linkList')
      this.reader.append(element('h4', 'Connections'))
      if (neighbors.length) {
        const nav = element('div', undefined, 'neighbor-pages')
        const range =
          neighbors.length > pageSize
            ? `${this.page * pageSize + 1}–${this.page * pageSize + shown.length} of ${neighbors.length} neighbors`
            : `${neighbors.length} ${neighbors.length === 1 ? 'neighbor' : 'neighbors'}`
        const count = element('span', range)
        count.setAttribute('role', 'status')
        nav.append(count)
        if (neighbors.length > pageSize) {
          const change = (offset) => {
            this.page += offset
            this.draw()
            this.reader
              .querySelector('.neighbor-pages button:not(:disabled)')
              ?.focus()
          }
          const controls = element('div', undefined, 'controls')
          const prev = button(
            '‹ Previous',
            () => change(-1),
            'Previous neighbors',
          )
          const next = button('Next ›', () => change(1), 'Next neighbors')
          prev.disabled = this.page === 0
          next.disabled = (this.page + 1) * pageSize >= neighbors.length
          controls.append(prev, next)
          nav.append(controls)
        }
        this.reader.append(nav)
      }
      this.reader.append(list)
      for (const [other, edges] of shown) {
        const b = button(nodes[other].name, () => this.go(other))
        b.setAttribute('data-neighbor', String(other))
        for (const [origin, , rel, source, mutual] of edges) {
          const direction = mutual
            ? '↔'
            : origin === this.focusIndex
              ? '→'
              : '←'
          const label = element('small', undefined, 'relation')
          const arrow = element('span', direction + ' ', 'direction')
          arrow.setAttribute(
            'aria-label',
            mutual
              ? 'Both directions'
              : origin === this.focusIndex
                ? 'Outgoing'
                : 'Incoming',
          )
          label.append(arrow, rel + ' · ' + source)
          b.append(label)
        }
        list.append(b)
      }
      if (!neighbors.length)
        list.append(element('small', 'No recorded connections.'))
      this.legend.append(
        element(
          'small',
          'Arrow points from subject to object. Select a line for its source.',
        ),
      )
      for (const kind of new Set(
        [...positions.keys()].map((id) => nodes[id].kind),
      )) {
        const label = element('span', '● ' + kind)
        label.style.color = tones[kind] || '#cbbdd5'
        this.legend.append(label)
      }
      if (
        nodes.length < this.data.total_nodes ||
        this.edgeCount < this.data.total_edges
      ) {
        this.notice.textContent = `Showing a local map of ${nodes.length} of ${this.data.total_nodes} nodes and ${this.edgeCount} of ${this.data.total_edges} relationships. Search the explorer to open a different neighborhood.`
        this.notice.hidden = false
      }
    }
  }
  customElements.define('harkness-knowledge-map', KnowledgeMap)
})()
