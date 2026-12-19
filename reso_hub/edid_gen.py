"""
Gerador de EDID proprio (CVT Reduced Blanking v1) + base EDID 1.4 com
extensao CTA-861, para o workflow "Golden EDID" do hub.

- cvt_rb_v1(): timing reduced-blanking (menos pixel clock / latencia, ideal LED).
  Ancoras validadas: 1920x1080@60 -> 138.50 MHz, 2560x1440@60 -> 241.50 MHz.
- build_edid(): bytes de um EDID 1.4 valido (128) ou com extensao CTA (256),
  com a resolucao custom como preferred timing. Deve fazer round-trip pelo
  parser de edid.py antes de ser aplicado a uma GPU real.
"""

# Constantes CVT Reduced Blanking v1 (VESA CVT 1.1/1.2)
_RB_H_BLANK = 160
_RB_H_SYNC = 32
_RB_H_BACK = 80          # h_blank/2
_RB_V_FPORCH = 3
_RB_MIN_V_BPORCH = 6
_RB_MIN_V_BLANK_US = 460.0
_CLOCK_STEP_HZ = 250_000  # 0.25 MHz

# Largura de V-sync por aspect ratio (tabela CVT); default p/ racios fora da tabela
_VSYNC_BY_ASPECT = {
    (4, 3): 4, (16, 9): 5, (16, 10): 6, (5, 4): 7, (15, 9): 7,
}


def _vsync_width(h_active, v_active):
    from math import gcd
    g = gcd(h_active, v_active) or 1
    return _VSYNC_BY_ASPECT.get((h_active // g, v_active // g), 10)


def cvt_rb_v1(h_active, v_active, refresh):
    """Timing CVT-RB v1. Devolve dict com totais, porches e pixel clock (Hz)."""
    h_total = h_active + _RB_H_BLANK
    h_front = _RB_H_BLANK - _RB_H_SYNC - _RB_H_BACK  # 48
    v_sync = _vsync_width(h_active, v_active)

    # Periodo horizontal estimado (us), reservando o vblank minimo de 460us
    h_period = (1_000_000.0 / refresh - _RB_MIN_V_BLANK_US) / (v_active + _RB_V_FPORCH)
    vbi_lines = int(_RB_MIN_V_BLANK_US / h_period) + 1
    min_vbi = _RB_V_FPORCH + v_sync + _RB_MIN_V_BPORCH
    if vbi_lines < min_vbi:
        vbi_lines = min_vbi

    v_total = v_active + vbi_lines
    v_back = vbi_lines - _RB_V_FPORCH - v_sync

    # Pixel clock = refresh * vtotal * htotal, truncado ao passo de 0.25 MHz
    raw = refresh * v_total * h_total
    pixel_clock = (raw // _CLOCK_STEP_HZ) * _CLOCK_STEP_HZ

    return {
        "h_active": h_active, "h_blank": _RB_H_BLANK, "h_total": h_total,
        "h_front": h_front, "h_sync": _RB_H_SYNC, "h_back": _RB_H_BACK,
        "v_active": v_active, "v_blank": vbi_lines, "v_total": v_total,
        "v_front": _RB_V_FPORCH, "v_sync": v_sync, "v_back": v_back,
        "pixel_clock_hz": pixel_clock, "refresh": refresh,
    }


def _pnp_id(letters):
    letters = (letters or "").upper()
    if len(letters) != 3 or not letters.isalpha():
        raise ValueError("PnP/manufacturer ID tem de ser 3 letras (ex.: NGT)")
    v = 0
    for i, ch in enumerate(letters):
        v |= ((ord(ch) - 64) & 0x1F) << (10 - 5 * i)
    return bytes([(v >> 8) & 0xFF, v & 0xFF])


def _dtd(t):
    """Detailed Timing Descriptor (18 bytes) a partir de um timing cvt_rb_v1."""
    clk = round(t["pixel_clock_hz"] / 10_000)  # unidades de 10 kHz
    ha, hb = t["h_active"], t["h_blank"]
    va, vb = t["v_active"], t["v_blank"]
    hfp, hsw = t["h_front"], t["h_sync"]
    vfp, vsw = t["v_front"], t["v_sync"]
    d = bytearray(18)
    d[0] = clk & 0xFF
    d[1] = (clk >> 8) & 0xFF
    d[2] = ha & 0xFF
    d[3] = hb & 0xFF
    d[4] = ((ha >> 8) & 0x0F) << 4 | ((hb >> 8) & 0x0F)
    d[5] = va & 0xFF
    d[6] = vb & 0xFF
    d[7] = ((va >> 8) & 0x0F) << 4 | ((vb >> 8) & 0x0F)
    d[8] = hfp & 0xFF
    d[9] = hsw & 0xFF
    d[10] = ((vfp & 0x0F) << 4) | (vsw & 0x0F)
    d[11] = (((hfp >> 8) & 0x03) << 6 | ((hsw >> 8) & 0x03) << 4
             | ((vfp >> 4) & 0x03) << 2 | ((vsw >> 4) & 0x03))
    d[12] = 0  # h image size mm (lo)
    d[13] = 0  # v image size mm (lo)
    d[14] = 0  # upper nibbles
    d[15] = 0  # h border
    d[16] = 0  # v border
    # flags: digital separate sync (0x18), Hsync+ (bit1), Vsync- (RB)
    d[17] = 0x18 | 0x02
    return bytes(d)


def _descriptor(tag, payload):
    """Display descriptor de 18 bytes: 00 00 00 <tag> 00 <payload(13)>."""
    d = bytearray(18)
    d[3] = tag
    body = payload[:13]
    d[5:5 + len(body)] = body
    return bytes(d)


def _monitor_name_desc(name):
    txt = (name or "Display")[:13].encode("ascii", "replace")
    body = bytearray(txt)
    if len(body) < 13:
        body.append(0x0A)  # terminador
        while len(body) < 13:
            body.append(0x20)  # padding com espacos
    return _descriptor(0xFC, bytes(body))


def _range_limits_desc(t):
    r = t["refresh"]
    hfreq_khz = t["pixel_clock_hz"] / t["h_total"] / 1000.0
    payload = bytes([
        max(1, r - 5), r + 5,                       # min/max vertical rate (Hz)
        max(1, int(hfreq_khz) - 10), int(hfreq_khz) + 10,  # min/max horiz (kHz)
        int(round(t["pixel_clock_hz"] / 10_000_000)) + 1,  # max pixel clock /10 MHz
        0x00,                                       # sem secondary GTF
        0x0A, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20,
    ])
    return _descriptor(0xFD, payload)


def _checksum(block):
    b = bytearray(block)
    b[-1] = (256 - (sum(b[:-1]) % 256)) % 256
    return bytes(b)


def _cta_extension(dtd):
    blk = bytearray(128)
    blk[0] = 0x02          # CTA tag
    blk[1] = 0x03          # revisao 3
    blk[2] = 0x04          # offset para os DTDs (sem data block collection)
    blk[3] = 0x01          # 1 native DTD, sem audio/underscan
    blk[4:4 + 18] = dtd    # mesmo timing como native
    return _checksum(blk)


def build_edid(h_active, v_active, refresh, name="LED", mfg="NGT",
               product=1, year=2026, with_cta=True):
    """Devolve os bytes de um EDID 1.4 (128) ou com extensao CTA-861 (256)."""
    t = cvt_rb_v1(h_active, v_active, refresh)
    dtd = _dtd(t)

    e = bytearray(128)
    e[0:8] = bytes([0x00, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0x00])
    e[8:10] = _pnp_id(mfg)
    e[10] = product & 0xFF
    e[11] = (product >> 8) & 0xFF
    e[12:16] = bytes([0, 0, 0, 0])      # serial
    e[16] = 0                            # semana
    e[17] = max(0, year - 1990) & 0xFF   # ano
    e[18] = 1                            # EDID 1
    e[19] = 4                            # .4
    e[20] = 0x80                         # entrada digital
    e[21] = 0                            # tamanho ecra (cm) indefinido
    e[22] = 0
    e[23] = 0x78                         # gamma 2.2
    e[24] = 0x02                         # preferred timing e nativo
    # chromaticidade sRGB (bytes 25-34)
    e[25:35] = bytes([0xEE, 0x91, 0xA3, 0x54, 0x4C, 0x99, 0x26, 0x0F, 0x50, 0x54])
    e[35:38] = bytes([0, 0, 0])          # established timings
    for i in range(38, 54, 2):           # standard timings nao usados
        e[i] = 0x01
        e[i + 1] = 0x01
    e[54:72] = dtd                       # DTD1 = preferred timing
    e[72:90] = _monitor_name_desc(name)  # nome do monitor
    e[90:108] = _range_limits_desc(t)    # limites de range
    e[108:126] = _descriptor(0x10, b"")  # dummy
    e[126] = 1 if with_cta else 0        # nº de extensoes
    base = _checksum(e)

    if not with_cta:
        return base
    return base + _cta_extension(dtd)
