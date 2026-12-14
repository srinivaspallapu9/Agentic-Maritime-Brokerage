import io
from datetime import datetime
from typing import List, Optional, Dict, Any
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    HRFlowable,
    KeepTogether,
)


def _draw_page_chrome(canvas, doc, quote_number: str):
    canvas.saveState()
    page_num = canvas.getPageNumber()
    width, height = letter

    # Subtle top running rule on continuation pages
    if page_num > 1:
        canvas.setFont("Helvetica-Bold", 8)
        canvas.setFillColor(colors.HexColor("#243746"))
        canvas.drawString(40, height - 26, f"FREIGHTQUOTE AI  |  OFFICIAL FREIGHT QUOTATION: {quote_number}")
        canvas.setStrokeColor(colors.HexColor("#D9D7D0"))
        canvas.setLineWidth(0.75)
        canvas.line(40, height - 32, width - 40, height - 32)

    # Footer with page numbering and commercial reference
    canvas.setStrokeColor(colors.HexColor("#D9D7D0"))
    canvas.setLineWidth(0.75)
    canvas.line(40, 34, width - 40, 34)
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(colors.HexColor("#64748b"))
    canvas.drawString(40, 22, "FreightQuote AI — Autonomous Maritime Brokerage & Route Intelligence | Customer Commercial Copy")
    canvas.drawRightString(width - 40, 22, f"Page {page_num}")
    canvas.restoreState()


def generate_quotation_pdf(
    quotation_number: str,
    created_at: datetime,
    customer_name: str,
    customer_email: str,
    company_name: str,
    origin: str,
    destination: str,
    cargo_type: str,
    container_type: str,
    container_quantity: int,
    total_weight_kg: float,
    selected_route_id: str,
    distance_nm: float,
    transit_days: float,
    transshipments: int,
    route_type: str,
    base_freight_usd: float,
    estimated_total_usd: float,
    strategy_used: str,
    trade_off_explanation: str = "",
    quotation_status: str = "GENERATED",
    display_currency: str = "USD",
    converted_amount: Optional[float] = None,
    exchange_rate: float = 1.0,
    exchange_rate_source: str = "USD Base Currency",
    fx_data_status: str = "USD_BASE",
    exchange_rate_timestamp: Optional[datetime] = None,
    valid_until: Optional[datetime] = None,
    weight_validation_status: Optional[str] = None,
    selected_route_score: Optional[float] = None,
    verified_intermediate_ports: Optional[List[str]] = None,
    candidate_routes_summary: Optional[List[Dict[str, Any]]] = None,
) -> bytes:
    """
    Generates an official, customer-safe multi-page PDF freight quotation using ReportLab.
    Never exposes internal carrier purchase cost breakdown, fuel/port/risk surcharges,
    operating costs, target margin, or brokerage profit.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=40,
        leftMargin=40,
        topMargin=44,
        bottomMargin=46,
    )

    styles = getSampleStyleSheet()
    harbor_slate = colors.HexColor("#243746")
    sea_green = colors.HexColor("#527C78")
    brass_color = colors.HexColor("#B18A58")
    paper_tint = colors.HexColor("#F9F8F5")
    border_grey = colors.HexColor("#D9D7D0")
    text_muted = colors.HexColor("#5B6875")

    title_style = ParagraphStyle(
        "DocTitle",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=20,
        leading=24,
        textColor=harbor_slate,
    )
    subtitle_style = ParagraphStyle(
        "DocSubtitle",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        leading=12.5,
        textColor=text_muted,
    )
    h2_style = ParagraphStyle(
        "SectionHeader",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=11,
        leading=15,
        textColor=harbor_slate,
        spaceBefore=4,
        spaceAfter=4,
    )
    body_style = ParagraphStyle(
        "BodyDark",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.8,
        leading=12.5,
        textColor=colors.HexColor("#1e293b"),
    )
    body_bold = ParagraphStyle(
        "BodyBold",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8.8,
        leading=12.5,
        textColor=harbor_slate,
    )
    disclaimer_style = ParagraphStyle(
        "Disclaimer",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=7.5,
        leading=11,
        textColor=text_muted,
    )

    elements = []

    valid_str = valid_until.strftime("%Y-%m-%d %H:%M UTC") if valid_until else "30 Days from Issuance"
    fx_ts_str = exchange_rate_timestamp.strftime("%Y-%m-%d %H:%M UTC") if exchange_rate_timestamp else created_at.strftime("%Y-%m-%d %H:%M UTC")

    # ======================== HEADER ========================
    header_table_data = [
        [
            Paragraph(
                "<b>FREIGHTQUOTE AI</b><br/>"
                "<font color='#527C78' size='9'><b>Autonomous Maritime Brokerage & Route Intelligence</b></font>",
                title_style,
            ),
            Paragraph(
                f"<b>OFFICIAL FREIGHT QUOTATION</b><br/>"
                f"<b>Quote Number:</b> {quotation_number}<br/>"
                f"<b>Issued:</b> {created_at.strftime('%Y-%m-%d %H:%M UTC')}<br/>"
                f"<b>Status:</b> {quotation_status}<br/>"
                f"<b>Valid Until:</b> {valid_str}",
                subtitle_style,
            ),
        ]
    ]
    header_table = Table(header_table_data, colWidths=[305, 225])
    header_table.setStyle(
        TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("ALIGN", (1, 0), (1, 0), "RIGHT"),
        ])
    )
    elements.append(header_table)
    elements.append(Spacer(1, 10))
    elements.append(HRFlowable(width="100%", thickness=1.5, color=harbor_slate, spaceAfter=12))

    # ======================== SECTION 1 ========================
    sec1_elements = [
        Paragraph("1. SHIPMENT & BROKERAGE SPECIFICATIONS", h2_style),
        Spacer(1, 4),
    ]
    specs_data = [
        [
            Paragraph("<b>Customer Name:</b>", body_style),
            Paragraph(customer_name, body_style),
            Paragraph("<b>Origin Port:</b>", body_style),
            Paragraph(f"<b>{origin}</b>", body_bold),
        ],
        [
            Paragraph("<b>Company / Org:</b>", body_style),
            Paragraph(company_name or "N/A", body_style),
            Paragraph("<b>Destination Port:</b>", body_style),
            Paragraph(f"<b>{destination}</b>", body_bold),
        ],
        [
            Paragraph("<b>Customer Email:</b>", body_style),
            Paragraph(customer_email, body_style),
            Paragraph("<b>Cargo Type:</b>", body_style),
            Paragraph(cargo_type, body_style),
        ],
        [
            Paragraph("<b>Container Type:</b>", body_style),
            Paragraph(container_type, body_style),
            Paragraph("<b>Container Quantity:</b>", body_style),
            Paragraph(f"{container_quantity} Unit(s)", body_bold),
        ],
        [
            Paragraph("<b>Total Cargo Weight:</b>", body_style),
            Paragraph(f"<b>{total_weight_kg:,.1f} kg</b>", body_bold),
            Paragraph("<b>Routing Strategy:</b>", body_style),
            Paragraph(strategy_used.upper(), body_bold),
        ],
    ]
    specs_table = Table(specs_data, colWidths=[112, 153, 118, 147])
    specs_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), paper_tint),
            ("BOX", (0, 0), (-1, -1), 0.75, border_grey),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, border_grey),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("LEFTPADDING", (0, 0), (-1, -1), 7),
            ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ])
    )
    sec1_elements.append(specs_table)
    sec1_elements.append(Spacer(1, 5))

    weight_basis_text = (
        f"<b>Weight & Tariff Pricing Basis:</b> Customer recorded cargo weight of <b>{total_weight_kg:,.1f} kg</b>. "
        "Current commercial quotation uses route/container tariff pricing (per container unit). "
        "No weight-based surcharge or unverified container capacity cap is applied."
    )
    if weight_validation_status and "WITHIN_VERIFIED_LIMIT" in weight_validation_status:
        weight_basis_text = (
            f"<b>Weight & Tariff Pricing Basis:</b> Cargo weight <b>{total_weight_kg:,.1f} kg</b> "
            "verified against configured container weight policy; tariff priced per container unit."
        )
    sec1_elements.append(Paragraph(weight_basis_text, disclaimer_style))
    sec1_elements.append(Spacer(1, 10))
    elements.append(KeepTogether(sec1_elements))

    # ======================== SECTION 2 ========================
    if transshipments == 0:
        interm_label = "Direct non-stop carriage (0 intermediate stops)"
    elif verified_intermediate_ports:
        interm_label = " -> ".join(verified_intermediate_ports)
    else:
        interm_label = f"{transshipments} stop(s) scheduled (intermediate port name not specified in tariff schedule)"

    sec2_elements = [
        Paragraph("2. SELECTED MARITIME ROUTE INTELLIGENCE", h2_style),
        Spacer(1, 4),
    ]
    route_data = [
        [
            Paragraph("<b>Route Identifier:</b>", body_style),
            Paragraph(f"<b>{selected_route_id}</b>", body_bold),
            Paragraph("<b>Service Type:</b>", body_style),
            Paragraph(route_type, body_bold),
        ],
        [
            Paragraph("<b>Corridor Lane:</b>", body_style),
            Paragraph(f"{origin} -> {destination}", body_style),
            Paragraph("<b>Optimization Strategy:</b>", body_style),
            Paragraph(strategy_used.upper(), body_style),
        ],
        [
            Paragraph("<b>Nautical Distance:</b>", body_style),
            Paragraph(f"{distance_nm:,.0f} NM", body_style),
            Paragraph("<b>Estimated Transit:</b>", body_style),
            Paragraph(f"{transit_days:.1f} Days", body_bold),
        ],
        [
            Paragraph("<b>Transshipments:</b>", body_style),
            Paragraph(f"{transshipments} stop(s)", body_style),
            Paragraph("<b>Intermediate Ports:</b>", body_style),
            Paragraph(interm_label, body_style),
        ],
    ]
    route_table = Table(route_data, colWidths=[112, 153, 118, 147])
    route_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), paper_tint),
            ("BOX", (0, 0), (-1, -1), 0.75, border_grey),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, border_grey),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("LEFTPADDING", (0, 0), (-1, -1), 7),
            ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ])
    )
    sec2_elements.append(route_table)
    sec2_elements.append(Spacer(1, 10))
    elements.append(KeepTogether(sec2_elements))

    # ======================== SECTION 3 ========================
    final_converted = converted_amount if converted_amount is not None else estimated_total_usd
    unit_commercial_usd = estimated_total_usd / max(1, container_quantity)

    sec3_elements = [
        Paragraph("3. COMMERCIAL QUOTATION SUMMARY", h2_style),
        Spacer(1, 4),
    ]
    pricing_data = [
        [
            Paragraph("<b><font color='#FFFFFF'>Commercial Item</font></b>", body_style),
            Paragraph("<b><font color='#FFFFFF'>Unit Rate (USD)</font></b>", body_style),
            Paragraph("<b><font color='#FFFFFF'>Quantity</font></b>", body_style),
            Paragraph("<b><font color='#FFFFFF'>Total (USD)</font></b>", body_style),
        ],
        [
            Paragraph(f"All-In Ocean Freight & Maritime Brokerage ({container_type})", body_style),
            Paragraph(f"${unit_commercial_usd:,.2f}", body_style),
            Paragraph(f"{container_quantity} Container(s)", body_style),
            Paragraph(f"<b>${estimated_total_usd:,.2f} USD</b>", body_bold),
        ],
        [
            Paragraph("Base USD Equivalent", body_style),
            Paragraph("-", body_style),
            Paragraph("-", body_style),
            Paragraph(f"${estimated_total_usd:,.2f} USD", body_style),
        ],
        [
            Paragraph(
                f"Display Currency Conversion ({display_currency})<br/>"
                f"<font size='7.5' color='#5B6875'>Rate: 1 USD = {exchange_rate:.6f} {display_currency} | Source: {exchange_rate_source} ({fx_data_status})<br/>"
                f"Timestamp: {fx_ts_str}</font>",
                body_style,
            ),
            Paragraph(f"{exchange_rate:.4f}", body_style),
            Paragraph(f"Valid: {valid_until.strftime('%Y-%m-%d') if valid_until else '30d'}", body_style),
            Paragraph(f"{display_currency} {final_converted:,.2f}", body_style),
        ],
        [
            Paragraph(f"<b>FINAL COMMERCIAL QUOTATION ({display_currency})</b>", body_bold),
            "",
            "",
            Paragraph(f"<b>{display_currency} {final_converted:,.2f}</b>", body_bold),
        ],
    ]
    pricing_table = Table(pricing_data, colWidths=[260, 90, 75, 105])
    pricing_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), harbor_slate),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
            ("BACKGROUND", (0, 1), (-1, -2), colors.white),
            ("GRID", (0, 0), (-1, -2), 0.5, border_grey),
            ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#E8ECEB")),
            ("LINEABOVE", (0, -1), (-1, -1), 1.5, sea_green),
            ("BOX", (0, 0), (-1, -1), 0.75, harbor_slate),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("LEFTPADDING", (0, 0), (-1, -1), 7),
            ("RIGHTPADDING", (0, 0), (-1, -1), 7),
            ("SPAN", (0, -1), (2, -1)),
        ])
    )
    sec3_elements.append(pricing_table)
    sec3_elements.append(Spacer(1, 10))
    elements.append(KeepTogether(sec3_elements))

    # ======================== SECTION 4 ========================
    sec4_elements = [
        Paragraph("4. ROUTE OPTIMIZATION EXPLANATION", h2_style),
        Spacer(1, 4),
    ]

    summary_rows = candidate_routes_summary or []
    eval_count = len(summary_rows) if summary_rows else 1
    sel_score_text = f"{selected_route_score:.1f}/100" if selected_route_score is not None else "N/A"
    next_best_row = next((r for r in summary_rows if r.get("route_id") != selected_route_id), None)
    next_best_text = (
        f"{next_best_row['route_id']} (Score: {next_best_row['route_score']:.1f}/100, {next_best_row['transit_days']:.1f}d)"
        if next_best_row
        else "None (Single route candidate)"
    )

    meta_table = Table(
        [
            [
                Paragraph(f"<b>Selected Route:</b> {selected_route_id} ({strategy_used.upper()})", body_style),
                Paragraph(f"<b>Composite Score:</b> {sel_score_text}", body_style),
            ],
            [
                Paragraph(f"<b>Alternatives Evaluated:</b> {eval_count}", body_style),
                Paragraph(f"<b>Next-Best Alternative:</b> {next_best_text}", body_style),
            ],
        ],
        colWidths=[265, 265],
    )
    meta_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), paper_tint),
            ("BOX", (0, 0), (-1, -1), 0.5, border_grey),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, border_grey),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("LEFTPADDING", (0, 0), (-1, -1), 7),
            ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ])
    )
    sec4_elements.append(meta_table)
    sec4_elements.append(Spacer(1, 6))

    if summary_rows:
        comp_data = [
            [
                Paragraph("<b>Route ID</b>", body_style),
                Paragraph("<b>Service Type</b>", body_style),
                Paragraph("<b>Distance (NM)</b>", body_style),
                Paragraph("<b>Transit (Days)</b>", body_style),
                Paragraph("<b>Stops</b>", body_style),
                Paragraph("<b>Score</b>", body_style),
                Paragraph("<b>Designation</b>", body_style),
            ]
        ]
        for r in summary_rows[:8]:
            tags = []
            if r.get("is_cheapest") in (True, "true"):
                tags.append("Cheapest")
            if r.get("is_fastest") in (True, "true"):
                tags.append("Fastest")
            if r.get("is_balanced") in (True, "true"):
                tags.append("Balanced")
            if r.get("route_id") == selected_route_id:
                tags.append("SELECTED")
            comp_data.append([
                Paragraph(str(r.get("route_id", "")), body_bold if r.get("route_id") == selected_route_id else body_style),
                Paragraph(str(r.get("route_type", "")), body_style),
                Paragraph(f"{float(r.get('distance_nm', 0)):,.0f}", body_style),
                Paragraph(f"{float(r.get('transit_days', 0)):.1f} d", body_style),
                Paragraph(str(r.get("transshipments", 0)), body_style),
                Paragraph(f"{float(r.get('route_score', 0)):.1f}", body_style),
                Paragraph(", ".join(tags) or "-", body_style),
            ])
        comp_table = Table(comp_data, colWidths=[60, 80, 75, 75, 45, 50, 145])
        comp_table.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EAE8E3")),
                ("GRID", (0, 0), (-1, -1), 0.5, border_grey),
                ("ALIGN", (2, 1), (5, -1), "RIGHT"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ])
        )
        sec4_elements.append(comp_table)
        sec4_elements.append(Spacer(1, 6))

    if trade_off_explanation:
        exp_table = Table([[Paragraph(f"<i>{trade_off_explanation}</i>", body_style)]], colWidths=[530])
        exp_table.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F2F6F5")),
                ("BOX", (0, 0), (-1, -1), 0.6, sea_green),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ("LEFTPADDING", (0, 0), (-1, -1), 9),
                ("RIGHTPADDING", (0, 0), (-1, -1), 9),
            ])
        )
        sec4_elements.append(exp_table)
    sec4_elements.append(Spacer(1, 10))
    elements.append(KeepTogether(sec4_elements))

    # ======================== SECTION 5 ========================
    sec5_elements = [
        Paragraph("5. COMMERCIAL TERMS & LEGAL DISCLAIMER", h2_style),
        Spacer(1, 4),
        Paragraph(
            f"<b>Quotation Validity & Conditions:</b> This official quotation ({quotation_number}) is valid until "
            f"<b>{valid_str}</b>. Prices represent commercial ocean freight and maritime brokerage quotations calculated "
            "from verified or reference tariff schedules and locked currency snapshots upon acceptance. "
            "Excluded charges unless expressly itemized: destination customs duties, VAT/GST, phytosanitary or customs inspections, "
            "port demurrage, and container detention beyond free days. Transit days are schedule planning estimates and not a live vessel ETA. "
            "Final booking requires formal booking confirmation and remains subject to carrier vessel space and equipment availability. "
            "Issued by FreightQuote AI Brokerage Engine.",
            disclaimer_style,
        ),
    ]
    elements.append(KeepTogether(sec5_elements))

    doc.build(
        elements,
        onFirstPage=lambda c, d: _draw_page_chrome(c, d, quotation_number),
        onLaterPages=lambda c, d: _draw_page_chrome(c, d, quotation_number),
    )
    buffer.seek(0)
    return buffer.getvalue()
