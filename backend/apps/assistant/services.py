import calendar
import os
import re
from datetime import date, datetime, timedelta

import requests
from django.db.models import Q, Sum
from django.utils import timezone
from django.utils.dateparse import parse_date

from apps.catalog.models import Medicine
from apps.common.exceptions import DomainError
from apps.common.utils import oid
from apps.inventory.models import Batch
from apps.inventory.services import get_inventory_alerts
from apps.purchases.models import Purchase
from apps.sales.models import Sale
from apps.suppliers.models import Supplier

from .models import CalendarEvent
from .serializers import CalendarEventSerializer


SYMPTOM_KEYWORDS = {
    "fever": ["paracetamol", "dolo", "crocin", "fever", "combiflam"],
    "pain": ["paracetamol", "dolo", "combiflam", "volini", "meftal", "pain"],
    "headache": ["crocin", "dolo", "paracetamol", "headache"],
    "acidity": ["pan-d", "pantocid", "omez", "gelusil", "eno", "acidity", "gerd"],
    "gas": ["gelusil", "eno", "pan-d", "gas", "bloating"],
    "cold": ["sinarest", "cetirizine", "cetcip", "allegra", "benadryl", "cold"],
    "cough": ["benadryl", "cough", "throat"],
    "allergy": ["cetirizine", "cetcip", "allegra", "allergy"],
    "diabetes": ["glycomet", "januvia", "amaryl", "galvus", "diabetes", "sugar"],
    "sugar": ["glycomet", "januvia", "amaryl", "galvus", "diabetes"],
    "bp": ["telma", "amlong", "atorva", "ecosprin", "hypertension", "cardiac"],
    "hypertension": ["telma", "amlong", "hypertension"],
    "vitamin": ["limcee", "becosules", "shelcal", "zincovit", "revital", "supradyn", "vitamin"],
    "immunity": ["limcee", "zincovit", "revital", "supradyn", "immunity"],
    "infection": ["augmentin", "amoxicillin", "azithral", "taxim", "ciplox", "bacterial"],
    "antibiotic": ["augmentin", "amoxicillin", "azithral", "taxim", "ciplox"],
}

STOP_WORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "for", "of", "in",
    "on", "to", "me", "my", "do", "does", "did", "you", "your", "have", "has", "had",
    "any", "all", "some", "show", "find", "check", "what", "which", "who", "why",
    "when", "where", "how", "much", "many", "price", "cost", "stock", "available",
    "availability", "medicine", "medicines", "tablet", "tablets", "capsule",
    "capsules", "syrup", "drug", "drugs", "pharmacy", "can", "could", "should",
    "would", "will", "may", "might", "i", "we", "buy", "need", "want", "about",
    "tell", "give", "list", "please", "with", "from", "into", "and", "or", "but",
    "not", "this", "that", "these", "those", "take", "taking", "use", "used",
    "using", "more", "info", "information", "explain", "difference", "between",
    "mechanism", "action", "effect", "effects", "side", "interaction", "interactions",
    "dosage", "dose", "indication", "indications", "warning", "warnings",
}


def resolve_month_bounds(month_param=None):
    """Return (year, month, start_date, end_date) from YYYY-MM string or current local month."""
    today = timezone.localdate()
    if not month_param:
        year, month = today.year, today.month
    else:
        match = re.fullmatch(r"(\d{4})-(\d{2})", str(month_param).strip())
        if not match:
            raise DomainError("Invalid month format. Expected YYYY-MM.", 400)
        year, month = int(match.group(1)), int(match.group(2))
        if not (1 <= month <= 12):
            raise DomainError("Month must be between 01 and 12.", 400)

    last_day = calendar.monthrange(year, month)[1]
    return year, month, date(year, month, 1), date(year, month, last_day)


def _system_event(event_id, title, event_date, event_type, category, details, time_str="", extra=None):
    payload = {
        "id": event_id,
        "_id": event_id,
        "title": title,
        "date": event_date.isoformat(),
        "time": time_str,
        "eventType": event_type,
        "category": category,
        "priority": "high" if event_type in ("expiry_expired", "expiry_critical") else "normal",
        "visibility": "system",
        "description": details,
        "isCompleted": False,
        "source": "system",
        "createdBy": None,
    }
    if extra:
        payload.update(extra)
    return payload


def get_calendar_events_for_user(user, month_param=None):
    """Aggregate custom CalendarEvents and role-scoped pharmacy system events for a month."""
    year, month, start_date, end_date = resolve_month_bounds(month_param)
    today = timezone.localdate()

    # 1. Custom scheduled events
    if user.role in ("admin", "staff"):
        custom_qs = CalendarEvent.objects.filter(
            event_date__range=(start_date, end_date)
        ).filter(Q(created_by=user) | Q(visibility="team"))
    else:
        custom_qs = CalendarEvent.objects.filter(
            event_date__range=(start_date, end_date), created_by=user
        )

    custom_events = []
    for item in CalendarEventSerializer(custom_qs.select_related("created_by"), many=True).data:
        item["category"] = "custom"
        custom_events.append(item)

    system_events = []

    # 2. System events: Batch expiries & purchases (staff/admin)
    if user.role in ("admin", "staff"):
        batches = (
            Batch.objects.filter(quantity__gt=0)
            .select_related("medicine")
            .order_by("expiry_date")
        )
        for batch in batches:
            exp_local_date = timezone.localtime(batch.expiry_date).date()
            if not (start_date <= exp_local_date <= end_date):
                continue
            days_left = (exp_local_date - today).days
            if days_left <= 0:
                ev_type = "expiry_expired"
                prefix = "Expired"
            elif days_left <= 30:
                ev_type = "expiry_critical"
                prefix = "Critical Expiry"
            elif days_left <= 60:
                ev_type = "expiry_warning"
                prefix = "Near Expiry"
            else:
                ev_type = "expiry_upcoming"
                prefix = "Batch Expiry"

            system_events.append(
                _system_event(
                    f"sys-batch-{batch.pk}",
                    f"{prefix}: {batch.medicine.name}",
                    exp_local_date,
                    ev_type,
                    "expiry",
                    f"Batch {batch.batch_number} • {batch.quantity} units remaining",
                    extra={
                        "batchId": oid(batch),
                        "batchNumber": batch.batch_number,
                        "medicineId": oid(batch.medicine),
                        "medicineName": batch.medicine.name,
                        "quantity": batch.quantity,
                    },
                )
            )

    if user.role == "admin":
        purchases = Purchase.objects.filter(
            purchase_date__date__range=(start_date, end_date)
        ).select_related("supplier")
        for po in purchases[:50]:
            po_date = timezone.localtime(po.purchase_date).date()
            system_events.append(
                _system_event(
                    f"sys-po-{po.pk}",
                    f"PO {po.purchase_number} ({po.supplier.name})",
                    po_date,
                    "purchase",
                    "purchase",
                    f"Purchase total ₹{po.total_amount:.2f} • Status: {po.status}",
                    timezone.localtime(po.purchase_date).strftime("%H:%M"),
                )
            )

    # 3. Sales / Orders
    sales_qs = Sale.objects.filter(created_at__date__range=(start_date, end_date))
    if user.role == "customer":
        sales_qs = sales_qs.filter(customer=user)
    for sale in sales_qs[:50]:
        sale_dt = timezone.localtime(sale.created_at)
        label = (
            f"Order {sale.invoice_number}"
            if user.role == "customer"
            else f"Sale {sale.invoice_number} ({sale.customer_name})"
        )
        system_events.append(
            _system_event(
                f"sys-sale-{sale.pk}",
                label,
                sale_dt.date(),
                "order" if user.role == "customer" else "sale",
                "sales",
                f"Amount ₹{sale.total_amount:.2f} via {sale.payment_method.upper()}",
                sale_dt.strftime("%H:%M"),
            )
        )

    combined = sorted(custom_events + system_events, key=lambda e: (e["date"], e.get("time") or "99:99"))

    return {
        "month": f"{year:04d}-{month:02d}",
        "events": combined,
        "summary": {
            "total": len(combined),
            "customCount": len(custom_events),
            "expiryCount": sum(1 for e in system_events if e["category"] == "expiry"),
            "purchaseCount": sum(1 for e in system_events if e["category"] == "purchase"),
            "salesCount": sum(1 for e in system_events if e["category"] == "sales"),
        },
    }


def _eligible_stock_map(medicine_ids):
    now = timezone.now()
    rows = (
        Batch.objects.filter(medicine_id__in=medicine_ids, quantity__gt=0, expiry_date__gt=now)
        .values("medicine_id")
        .annotate(total=Sum("quantity"))
    )
    return {r["medicine_id"]: r["total"] or 0 for r in rows}


def search_medicines_for_chat(message, limit=5):
    """Find medicines matching query words or symptom keywords with live eligible stock."""
    lowered = message.lower()
    terms = []
    for kw, mapped in SYMPTOM_KEYWORDS.items():
        if kw in lowered:
            terms.extend(mapped)

    raw_words = [w for w in re.findall(r"[a-zA-Z0-9\-]+", lowered) if len(w) >= 3 and w not in STOP_WORDS]
    terms.extend(raw_words)
    terms = list(dict.fromkeys(terms))

    if not terms:
        return []

    query = Q()
    for term in terms[:8]:
        query |= (
            Q(name__icontains=term)
            | Q(generic_name__icontains=term)
            | Q(category_name__icontains=term)
            | Q(medical_use__icontains=term)
        )

    meds = list(Medicine.objects.filter(is_active=True, status="unarchived").filter(query).distinct())
    if not meds:
        return []

    def relevance_score(med):
        name_l = (med.name or "").lower()
        gen_l = (med.generic_name or "").lower()
        cat_l = (med.category_name or "").lower()
        use_l = (med.medical_use or "").lower()
        score = 0
        for term in terms:
            if term in name_l:
                score += 10
            elif term in gen_l:
                score += 6
            elif term in use_l:
                score += 3
            elif term in cat_l:
                score += 1
        return (-score, name_l)

    meds.sort(key=relevance_score)
    meds = meds[:limit]

    stock_map = _eligible_stock_map([m.pk for m in meds])
    return [
        {
            "id": oid(m),
            "name": m.name,
            "genericName": m.generic_name,
            "price": m.price,
            "medicalUse": m.medical_use,
            "eligibleStock": stock_map.get(m.pk, 0),
        }
        for m in meds
    ]


def _extract_reminder_from_message(message, user):
    """If the user asks to create a reminder/schedule, persist a CalendarEvent and return it."""
    lowered = message.lower()
    if not any(trigger in lowered for trigger in ("remind me", "add reminder", "create reminder", "schedule ")):
        return None

    today = timezone.localdate()
    event_date = today + timedelta(days=1)

    date_match = re.search(r"\b(\d{4}-\d{2}-\d{2})\b", message)
    if date_match:
        parsed = parse_date(date_match.group(1))
        if parsed:
            event_date = parsed
    elif "today" in lowered:
        event_date = today
    elif "next week" in lowered:
        event_date = today + timedelta(days=7)

    # Extract concise title by stripping common lead-in phrases
    cleaned = re.sub(
        r"^(please\s+)?(remind me|add reminder|create reminder|schedule)\s*(to|for|about|on)?\s*",
        "",
        message.strip(),
        flags=re.IGNORECASE,
    )
    cleaned = re.sub(r"\b(on\s+)?\d{4}-\d{2}-\d{2}\b", "", cleaned).strip()
    cleaned = re.sub(r"\b(today|tomorrow|next week)\b", "", cleaned, flags=re.IGNORECASE).strip(" ,.-")
    title = (cleaned[:120] if cleaned else "Pharmacy Reminder").strip()
    if not title:
        title = "Pharmacy Reminder"

    event_type = "refill" if "refill" in lowered else "audit" if "audit" in lowered or "stock" in lowered else "reminder"
    created = CalendarEvent.objects.create(
        title=title[0].upper() + title[1:],
        event_date=event_date,
        event_type=event_type,
        priority="normal",
        visibility="personal",
        description=f"Created via PharmaCare AI Assistant: {message.strip()}",
        created_by=user,
    )
    return created


def _role_suggestions(role):
    if role == "admin":
        return [
            "Show expiry & low-stock alerts",
            "Today's sales summary",
            "What is on my calendar?",
            "Remind me tomorrow to review suppliers",
        ]
    if role == "staff":
        return [
            "Show expiry & low-stock alerts",
            "Check Paracetamol 500mg stock",
            "Today's sales summary",
            "Remind me tomorrow to check shelf expiry",
        ]
    return [
        "Medicines for fever & headache",
        "Check Dolo 650mg price & stock",
        "Show my recent orders",
        "Remind me tomorrow for medicine refill",
    ]


def _local_reply(reply, suggestions, *, matched=True, cards=None, action_performed=None):
    return {
        "reply": reply,
        "cards": cards or [],
        "suggestions": suggestions,
        "actionPerformed": action_performed,
        "provider": "PharmaCare Local AI",
        "matched": matched,
    }


def build_local_ai_response(user, message):
    """Generate a live-database-grounded reply without requiring any external API key."""
    text = (message or "").strip()
    lowered = text.lower()
    suggestions = _role_suggestions(user.role)

    # 1. Reminder creation intent
    created_event = _extract_reminder_from_message(text, user)
    if created_event:
        return _local_reply(
            f"Done, **{user.name}**! I added **{created_event.title}** to your Calendar for "
            f"**{created_event.event_date.strftime('%d %b %Y')}**.",
            ["What is on my calendar?", *suggestions[:2]],
            action_performed={
                "type": "calendar_event_created",
                "event": CalendarEventSerializer(created_event).data,
            },
        )

    # 2. Greeting / help
    if re.fullmatch(r"(hi|hello|hey|namaste|help|what can you do\??)[!.]*", lowered):
        role_note = (
            "expiry alerts, low-stock items, sales revenue, suppliers, medicine lookup, and calendar scheduling"
            if user.role in ("admin", "staff")
            else "finding medicines by name or symptom, checking stock & prices (₹), reviewing your orders, and setting refill reminders on your calendar"
        )
        return _local_reply(
            f"Hello **{user.name}**! I'm **PharmaCare AI**. Ask me about {role_note}.",
            suggestions,
        )

    # 3. Calendar / schedule query
    if any(k in lowered for k in ("calendar", "schedule", "upcoming", "reminder", "events", "agenda")):
        today = timezone.localdate()
        upcoming_end = today + timedelta(days=14)
        events_qs = CalendarEvent.objects.filter(
            event_date__range=(today, upcoming_end), is_completed=False
        )
        if user.role in ("admin", "staff"):
            events_qs = events_qs.filter(Q(created_by=user) | Q(visibility="team"))
        else:
            events_qs = events_qs.filter(created_by=user)

        upcoming = list(events_qs[:5])
        lines = [
            f"- **{ev.event_date.strftime('%d %b')}**: {ev.title} ({ev.get_event_type_display()})"
            for ev in upcoming
        ]
        if user.role in ("admin", "staff"):
            soon_batches = Batch.objects.filter(
                quantity__gt=0,
                expiry_date__date__range=(today, upcoming_end),
            ).select_related("medicine")[:3]
            for b in soon_batches:
                exp_d = timezone.localtime(b.expiry_date).date()
                lines.append(f"- **{exp_d.strftime('%d %b')}**: Batch `{b.batch_number}` ({b.medicine.name}) expires")

        reply = (
            "Here is your upcoming schedule for the next 14 days:\n" + "\n".join(lines)
            if lines
            else "Your calendar is clear for the next 14 days! You can say *\"Remind me tomorrow to ...\"* or open the **Calendar** page to add events."
        )
        return _local_reply(reply, suggestions)

    # 4. Expiry & Low-Stock Alerts
    if any(k in lowered for k in ("expiry", "expired", "low stock", "low-stock", "out of stock", "alert", "reorder")):
        if user.role not in ("admin", "staff"):
            return _local_reply(
                "Detailed batch expiry and reorder alerts are restricted to Pharmacy Staff and Admin. "
                "You can ask me about any medicine's availability or price instead!",
                _role_suggestions("customer"),
            )
        alerts = get_inventory_alerts()
        summary = alerts["summary"]
        expired_names = ", ".join(b["medicine"]["name"] for b in alerts["expiryAlerts"]["expired"][:3]) or "None"
        critical_names = ", ".join(b["medicine"]["name"] for b in alerts["expiryAlerts"]["critical"][:3]) or "None"
        low_names = ", ".join(m["name"] for m in alerts["stockAlerts"]["lowStock"][:4]) or "None"
        return _local_reply(
            f"**Inventory Health Summary**:\n"
            f"- Expired batches: **{summary['expiredCount']}** ({expired_names})\n"
            f"- Critical (<30d expiry): **{summary['criticalCount']}** ({critical_names})\n"
            f"- Warning (31-60d expiry): **{summary['warningCount']}**\n"
            f"- Low-stock medicines: **{summary['lowStockCount']}** ({low_names})\n"
            f"- Out of stock: **{summary['outOfStockCount']}**",
            suggestions,
        )

    # 5. Sales / Revenue / Orders
    if any(k in lowered for k in ("sale", "sales", "revenue", "order", "orders", "invoice", "billing")):
        if user.role in ("admin", "staff"):
            today_start = timezone.localtime(timezone.now()).replace(hour=0, minute=0, second=0, microsecond=0)
            today_sales = Sale.objects.filter(
                created_at__gte=today_start, status__in=["completed", "partially_refunded"]
            )
            today_total = sum(s.total_amount for s in today_sales)
            recent = list(Sale.objects.all()[:3])
            recent_lines = "\n".join(
                f"- `{s.invoice_number}`: ₹{s.total_amount:.2f} ({s.customer_name})" for s in recent
            ) or "- No sales recorded yet."
            return _local_reply(
                f"**Today's Sales**: **{today_sales.count()}** orders totaling **₹{today_total:.2f}**.\n\n"
                f"**Recent Invoices**:\n{recent_lines}",
                suggestions,
            )
        my_orders = list(Sale.objects.filter(customer=user)[:5])
        if not my_orders:
            reply = f"You don't have any orders yet, **{user.name}**. Visit **Browse Medicines** to place your first order!"
        else:
            lines = "\n".join(
                f"- `{o.invoice_number}` on {timezone.localtime(o.created_at).strftime('%d %b %Y')}: **₹{o.total_amount:.2f}** ({o.status})"
                for o in my_orders
            )
            reply = f"Here are your recent orders, **{user.name}**:\n{lines}"
        return _local_reply(reply, suggestions)

    # 6. Suppliers (Admin)
    if "supplier" in lowered and user.role == "admin":
        suppliers = list(Supplier.objects.filter(is_active=True)[:6])
        lines = "\n".join(f"- **{s.name}** (Contact: {s.contact_person}, {s.phone})" for s in suppliers)
        return _local_reply(f"**Active Pharmaceutical Suppliers ({len(suppliers)})**:\n{lines}", suggestions)

    # 7. FEFO / GST / Policy questions
    if "fefo" in lowered or "gst" in lowered:
        return _local_reply(
            "**PharmaCare Inventory & Billing Rules**:\n"
            "- **FEFO Engine**: Sales automatically allocate stock from the non-expired batch with the earliest expiry date.\n"
            "- **Expired Shield**: Expired batches (`expiry <= today`) are blocked from sale.\n"
            "- **GST Invoices**: Tax rates (5% or 12% GST) are calculated per medicine with printable GSTIN receipts.",
            suggestions,
        )

    # 8. Medicine search by name / generic / symptom
    med_cards = search_medicines_for_chat(text, limit=5)
    if med_cards:
        lines = [
            f"- **{m['name']}** ({m['genericName']}) — **₹{m['price']:.2f}** • "
            f"{'In Stock (' + str(m['eligibleStock']) + ')' if m['eligibleStock'] > 0 else 'Out of Stock'}"
            for m in med_cards
        ]
        return _local_reply(
            "Here are matching medicines from the PharmaCare catalogue:\n"
            + "\n".join(lines)
            + "\n\n*Note: Please consult a licensed doctor or pharmacist before taking prescription medicines.*",
            suggestions,
            cards=med_cards,
        )

    return _local_reply(
        f"I couldn't find a direct match in the local pharmacy database for that, **{user.name}**. "
        "Try asking about a medicine in stock (e.g. *Dolo 650mg* or *fever*), your **calendar**, or **orders/sales**.",
        suggestions,
        matched=False,
    )


def _extract_search_topic(message):
    words = [w for w in re.findall(r"[a-zA-Z0-9\-]+", message.lower()) if len(w) >= 3 and w not in STOP_WORDS]
    return " ".join(words[:5]) if words else message.strip()


def _query_configured_llm(user, message):
    """Call Gemini, OpenAI, or Groq API if a corresponding key is configured in environment."""
    system_prompt = (
        f"You are PharmaCare AI, a helpful Indian pharmacy assistant talking to {user.name} (role: {user.role}). "
        "Answer clearly and concisely. For medical or dosage questions, include a brief reminder to consult a doctor or pharmacist."
    )

    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if gemini_key:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={gemini_key}"
            resp = requests.post(
                url,
                json={"contents": [{"parts": [{"text": f"{system_prompt}\n\nUser question: {message}"}]}]},
                timeout=10,
            )
            if resp.ok:
                data = resp.json()
                text = data["candidates"][0]["content"]["parts"][0]["text"]
                return text.strip(), "External API (Gemini)"
        except Exception:
            pass

    openai_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if openai_key:
        try:
            resp = requests.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {openai_key}"},
                json={
                    "model": "gpt-4o-mini",
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": message},
                    ],
                },
                timeout=10,
            )
            if resp.ok:
                data = resp.json()
                return data["choices"][0]["message"]["content"].strip(), "External API (OpenAI)"
        except Exception:
            pass

    groq_key = os.environ.get("GROQ_API_KEY", "").strip()
    if groq_key:
        try:
            resp = requests.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {groq_key}"},
                json={
                    "model": "llama-3.1-8b-instant",
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": message},
                    ],
                },
                timeout=10,
            )
            if resp.ok:
                data = resp.json()
                return data["choices"][0]["message"]["content"].strip(), "External API (Groq)"
        except Exception:
            pass

    return None, None


def _query_public_external_apis(message):
    """Fallback to free no-key public APIs (OpenFDA drug labels, then Wikipedia) when native DB has no answer."""
    topic = _extract_search_topic(message)
    if not topic:
        return None, None

    # 1. OpenFDA Drug Label lookup
    try:
        fda_resp = requests.get(
            "https://api.fda.gov/drug/label.json",
            params={"search": f'openfda.brand_name:"{topic}" openfda.generic_name:"{topic}"', "limit": 1},
            timeout=6,
        )
        if fda_resp.ok:
            results = fda_resp.json().get("results") or []
            if results:
                entry = results[0]
                brand = ", ".join((entry.get("openfda", {}).get("brand_name") or [])[:2]) or topic.title()
                indications = " ".join((entry.get("indications_and_usage") or [])[:1])[:450].strip()
                warnings = " ".join((entry.get("warnings") or entry.get("do_not_use") or [])[:1])[:300].strip()
                parts = [f"**{brand}** *(via OpenFDA Drug Reference)*:"]
                if indications:
                    parts.append(indications)
                if warnings:
                    parts.append(f"**Caution:** {warnings}")
                parts.append("*Note: Consult a licensed physician or pharmacist before use.*")
                return "\n\n".join(parts), "External API (OpenFDA)"
    except Exception:
        pass

    # 2. Wikipedia OpenSearch + Summary lookup
    try:
        search_resp = requests.get(
            "https://en.wikipedia.org/w/api.php",
            params={"action": "opensearch", "search": topic, "limit": 1, "namespace": 0, "format": "json"},
            headers={"User-Agent": "PharmaCareAssistant/1.0"},
            timeout=6,
        )
        if search_resp.ok:
            payload = search_resp.json()
            titles = payload[1] if isinstance(payload, list) and len(payload) > 1 else []
            if titles:
                page_title = titles[0].replace(" ", "_")
                summary_resp = requests.get(
                    f"https://en.wikipedia.org/api/rest_v1/page/summary/{page_title}",
                    headers={"User-Agent": "PharmaCareAssistant/1.0"},
                    timeout=6,
                )
                if summary_resp.ok:
                    summary = summary_resp.json()
                    extract = (summary.get("extract") or "").strip()
                    if extract:
                        title_label = summary.get("title") or titles[0]
                        return (
                            f"**{title_label}** *(External Reference)*:\n{extract[:650]}"
                            + ("..." if len(extract) > 650 else ""),
                            "External API (Wikipedia)",
                        )
    except Exception:
        pass

    return None, None


def generate_chat_reply(user, message):
    """Answer via PharmaCare Local AI first; fall back to external LLM or public medical APIs if unmatched."""
    result = build_local_ai_response(user, message)
    matched = result.pop("matched", True)
    if matched:
        return result

    ext_reply, ext_provider = _query_configured_llm(user, message)
    if not ext_reply:
        ext_reply, ext_provider = _query_public_external_apis(message)

    if ext_reply:
        result["reply"] = ext_reply
        result["provider"] = ext_provider

    return result
