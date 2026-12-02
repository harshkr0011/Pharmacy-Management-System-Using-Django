from datetime import timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.accounts.models import User
from apps.catalog.models import Category, Medicine
from apps.suppliers.models import Supplier
from apps.inventory.models import Batch
from apps.inventory.services import sync_medicine_quantity
from apps.auditing.models import StockMovement, AuditLog


USERS = [
    ("Harsh", "admin@pharmacare.in", "Admin@123", "admin", "+91 98450 11001"),
    ("Harsh", "admin@pharmacare.com", "Admin@123", "admin", "+91 98450 11001"),
    ("Harsh", "harsh@pharmacare.in", "Admin@123", "admin", "+91 98450 11001"),
    ("Dheeraj", "staff@pharmacare.in", "Staff@123", "staff", "+91 98450 22002"),
    ("Dheeraj", "staff@pharmacare.com", "Staff@123", "staff", "+91 98450 22002"),
    ("Dheeraj", "dheeraj@pharmacare.in", "Staff@123", "staff", "+91 98450 22002"),
    ("Ashmit", "customer@pharmacare.in", "Customer@123", "customer", "+91 98450 33003"),
    ("Ashmit", "customer@pharmacare.com", "Customer@123", "customer", "+91 98450 33003"),
    ("Ashmit", "ashmit@pharmacare.in", "Customer@123", "customer", "+91 98450 33003"),
    ("Kirti", "kirti@pharmacare.in", "Customer@123", "customer", "+91 98450 44004"),
]

CATEGORIES = [
    ("Analgesics & Pain Relief", "Pain relief, fever reduction and antipyretics"),
    ("Antibiotics & Antimicrobials", "Broad and narrow spectrum bacterial infection treatments"),
    ("Antihistamines & Cold", "Allergy relief, sneezing and cold symptomatic care"),
    ("Gastrointestinal & Antacids", "Acidity, PPIs, gas and digestive health"),
    ("Cardiovascular & BP", "Hypertension, cholesterol and cardiac health"),
    ("Antidiabetics", "Blood sugar control and type-2 diabetes care"),
    ("Vitamins & Immunity Boosters", "Daily multivitamins, Vitamin C and zinc"),
]

SUPPLIERS = [
    (
        "Sun Pharma Distributors Pvt Ltd",
        "Suresh Menon",
        "orders@sunpharma.in",
        "+91 22 4324 0000",
        "Plot No. 201, Goregaon East Industrial Estate, Mumbai, Maharashtra - 400063",
    ),
    (
        "Cipla Medpro Logistics India",
        "Ananya Deshmukh",
        "supply@ciplamedpro.in",
        "+91 79 2656 1111",
        "Cipla House, Peninsula Business Park, Lower Parel, Mumbai, Maharashtra - 400013",
    ),
    (
        "Dr. Reddy's Healthcare Logistics",
        "Venkatesh Rao",
        "logistics@drreddys.in",
        "+91 40 4900 2222",
        "Road No. 3, Banjara Hills, Hyderabad, Telangana - 500034",
    ),
    (
        "Mankind Lifesciences Wholesale",
        "Vikram Singh",
        "contact@mankindpharma.in",
        "+91 11 4654 3333",
        "208 Okhla Industrial Area, Phase III, New Delhi - 110020",
    ),
]

MEDICINES = [
    ("Dolo 650mg Tablet", "Paracetamol 650mg", "Micro Labs Ltd", "Analgesics & Pain Relief", "MED-DOLO-650", "8901234567890", "India's trusted fever and pain relief tablet with 650mg paracetamol formulation.", 25, 5, 32.0, "Fever reduction and headache relief"),
    ("Paracetamol 500mg", "Acetaminophen / Paracetamol", "Cipla Ltd", "Analgesics & Pain Relief", "MED-PARA-500", "8901234567891", "Standard antipyretic and mild pain reliever tablet.", 20, 5, 24.0, "Mild pain and fever relief"),
    ("Augmentin 625 Duo Tablet", "Amoxicillin 500mg + Potassium Clavulanate 125mg", "GlaxoSmithKline Pharmaceuticals India", "Antibiotics & Antimicrobials", "MED-AUG-625", "8901234567892", "Gold-standard broad spectrum antibiotic for respiratory and skin infections.", 15, 12, 195.0, "Bacterial ENT and chest infections"),
    ("Amoxicillin 500mg", "Amoxicillin Trihydrate", "Alkem Laboratories", "Antibiotics & Antimicrobials", "MED-AMOX-500", "8901234567893", "Broad-spectrum antibiotic capsules.", 15, 12, 85.0, "Bacterial infections"),
    ("Cetcip 10mg Tablet", "Cetirizine Hydrochloride", "Cipla Ltd", "Antihistamines & Cold", "MED-CET-010", "8901234567894", "Fast non-drowsy relief from allergic rhinitis, runny nose, and hives.", 10, 5, 42.0, "Allergies and sneezing"),
    ("Cetirizine 10mg", "Cetirizine Hydrochloride", "Dr. Reddy's Laboratories", "Antihistamines & Cold", "MED-CET-GEN", "8901234567895", "Anti-allergy medication.", 10, 5, 35.0, "Allergy relief"),
    ("Pan-D Capsule", "Pantoprazole 40mg + Domperidone 30mg SR", "Alkem Laboratories Ltd", "Gastrointestinal & Antacids", "MED-PAND-040", "8901234567896", "Sustained-release capsule for severe acidity, GERD, nausea, and heartburn.", 20, 5, 168.0, "Acidity and gastro-oesophageal reflux"),
    ("Glycomet 500mg SR Tablet", "Metformin Hydrochloride (Sustained Release)", "USV Pvt Ltd", "Antidiabetics", "MED-GLYC-500", "8901234567897", "First-line sustained release oral therapy for type 2 diabetes management.", 30, 5, 52.0, "Type 2 Diabetes mellitus blood sugar regulation"),
    ("Combiflam Tablet", "Ibuprofen 400mg + Paracetamol 325mg", "Sanofi India Ltd", "Analgesics & Pain Relief", "MED-COMB-400", "8901234567898", "Combination therapy for severe body pain, dental aches, and inflammation.", 15, 5, 48.0, "Dental pain, joint aches, and fever"),
    ("Limcee 500mg Chewable (Orange)", "Vitamin C / Ascorbic Acid 500mg", "Abbott India Ltd", "Vitamins & Immunity Boosters", "MED-LIMC-500", "8901234567899", "Delicious orange chewable Vitamin C tablets for daily immunity boosting.", 20, 5, 26.5, "Immunity and antioxidant support"),
    ("Crocin Advance 500mg Tablet", "Paracetamol (Fast Release) 500mg", "GlaxoSmithKline Pharmaceuticals India", "Analgesics & Pain Relief", "MED-CROC-500", "8901234567900", "Fast-acting headache and fever relief tablet with Optizorb fast absorption technology.", 25, 5, 18.0, "Headaches, muscular aches, and fever"),
    ("Volini Pain Relief Gel 30g", "Diclofenac Diethylamine + Linseed Oil + Methyl Salicylate", "Sun Pharma Laboratories Ltd", "Analgesics & Pain Relief", "MED-VOLI-030", "8901234567901", "Quick-absorbing topical analgesic pain relief ointment for joint aches, sprains, and back pain.", 15, 12, 95.0, "Backache, neck pain, and joint stiffness"),
    ("Meftal-Spas Tablet", "Mefenamic Acid 250mg + Dicyclomine HCl 10mg", "Blue Cross Laboratories Ltd", "Analgesics & Pain Relief", "MED-MEFT-250", "8901234567902", "Antispasmodic and analgesic medication for stomach cramps, spasmodic colic, and abdominal discomfort.", 20, 5, 46.0, "Abdominal colic and smooth muscle spasm"),
    ("Azithral 500mg Tablet", "Azithromycin 500mg", "Alembic Pharmaceuticals Ltd", "Antibiotics & Antimicrobials", "MED-AZIT-500", "8901234567903", "Broad-spectrum macrolide antibiotic for respiratory tract infections, tonsillitis, and sinusitis.", 15, 12, 125.0, "Bacterial chest and throat infections"),
    ("Taxim-O 200mg Tablet", "Cefixime 200mg", "Alkem Laboratories Ltd", "Antibiotics & Antimicrobials", "MED-TAXI-200", "8901234567904", "Potent oral third-generation cephalosporin for uncomplicated urinary tract and typhoid infections.", 20, 12, 108.0, "Typhoid fever and bacterial UTI"),
    ("Ciplox 500mg Tablet", "Ciprofloxacin Hydrochloride 500mg", "Cipla Ltd", "Antibiotics & Antimicrobials", "MED-CIPL-500", "8901234567905", "Fluoroquinolone antibiotic for intestinal, bone, joint, and soft tissue infections.", 15, 12, 42.0, "Bacterial enteritis and skin infections"),
    ("Allegra 120mg Tablet", "Fexofenadine Hydrochloride 120mg", "Sanofi India Ltd", "Antihistamines & Cold", "MED-ALLEG-120", "8901234567906", "24-hour non-sedating relief from chronic allergic rhinitis, watery eyes, and hives.", 15, 12, 198.0, "Non-drowsy allergy and pollen relief"),
    ("Sinarest New Tablet", "Paracetamol 500mg + Phenylephrine 10mg + Chlorpheniramine 2mg", "Centaur Pharmaceuticals Pvt Ltd", "Antihistamines & Cold", "MED-SINA-500", "8901234567907", "Comprehensive cold and flu formula clearing nasal congestion, headache, and runny nose.", 25, 5, 62.0, "Common cold, nasal congestion, and sinus pain"),
    ("Benadryl Cough Syrup 100ml", "Diphenhydramine HCl + Ammonium Chloride + Sodium Citrate", "Johnson & Johnson India", "Antihistamines & Cold", "MED-BENA-100", "8901234567908", "Doctor-trusted soothing cough syrup that relieves tickly dry cough and irritated throat.", 20, 5, 115.0, "Dry throat irritation and allergic cough"),
    ("Pantocid 40mg Tablet", "Pantoprazole Sodium 40mg", "Sun Pharma Laboratories Ltd", "Gastrointestinal & Antacids", "MED-PANT-040", "8901234567909", "Proton-pump inhibitor that inhibits stomach acid secretion to treat and heal gastric ulcers.", 25, 5, 92.0, "Hyperacidity and peptic ulcer therapy"),
    ("Gelusil MPS Liquid (Mint Flavor) 200ml", "Aluminium Hydroxide + Magnesium Hydroxide + Simethicone", "Pfizer India Ltd", "Gastrointestinal & Antacids", "MED-GELU-200", "8901234567910", "Instant acid neutralization antacid liquid with antiflatulent action for heartburn and gas.", 20, 5, 128.0, "Acid indigestion, heartburn, and bloating"),
    ("Omez 20mg Capsule", "Omeprazole 20mg", "Dr. Reddy's Laboratories", "Gastrointestinal & Antacids", "MED-OMEZ-020", "8901234567911", "Rapid control of gastroesophageal reflux disease (GERD) and active duodenal ulcers.", 20, 5, 58.0, "GERD and gastric mucosal acid protection"),
    ("Eno Regular Fruit Salt Sachet (5g)", "Sodium Bicarbonate + Citric Acid (Effervescent)", "GlaxoSmithKline Consumer Healthcare", "Gastrointestinal & Antacids", "MED-ENO-005", "8901234567912", "Effervescent fast antacid that starts working in 6 seconds against gastric discomfort.", 50, 5, 9.0, "Fast relief from acidity and heavy stomach"),
    ("Telma 40mg Tablet", "Telmisartan 40mg", "Glenmark Pharmaceuticals Ltd", "Cardiovascular & BP", "MED-TELM-040", "8901234567913", "Angiotensin II receptor antagonist for effective 24-hour blood pressure management.", 25, 5, 112.0, "Hypertension and cardiac risk reduction"),
    ("Amlong 5mg Tablet", "Amlodipine Besylate 5mg", "Micro Labs Ltd", "Cardiovascular & BP", "MED-AMLO-005", "8901234567914", "Calcium channel blocker that improves arterial flow and controls elevated blood pressure.", 20, 5, 45.0, "Essential hypertension and chronic angina"),
    ("Atorva 20mg Tablet", "Atorvastatin Calcium 20mg", "Zydus Cadila Healthcare", "Cardiovascular & BP", "MED-ATOR-020", "8901234567915", "Potent statin that lowers harmful LDL cholesterol and triglycerides in cardiovascular care.", 20, 5, 135.0, "Hypercholesterolemia and arterial health"),
    ("Ecosprin 75mg Gastro-Resistant Tablet", "Low-Dose Aspirin 75mg", "USV Pvt Ltd", "Cardiovascular & BP", "MED-ECOS-075", "8901234567916", "Enteric-coated antiplatelet medication preventing secondary cardiac events and stroke.", 30, 5, 9.5, "Blood clot prevention in cardiac health"),
    ("Januvia 100mg Tablet", "Sitagliptin 100mg", "MSD Pharmaceuticals India", "Antidiabetics", "MED-JANU-100", "8901234567917", "DPP-4 inhibitor that stimulates physiological insulin release when blood glucose is elevated.", 15, 12, 385.0, "Type 2 diabetes glycemic regulation"),
    ("Amaryl 1mg Tablet", "Glimepiride 1mg", "Sanofi India Ltd", "Antidiabetics", "MED-AMAR-001", "8901234567918", "Third-generation sulfonylurea for effective blood glucose reduction with lower insulin resistance.", 25, 5, 74.0, "Type 2 diabetes management"),
    ("Galvus Met 50mg/500mg Tablet", "Vildagliptin 50mg + Metformin HCl 500mg", "Novartis India Ltd", "Antidiabetics", "MED-GALV-500", "8901234567919", "Complementary dual antidiabetic agent combining incretin enhancer with hepatic glucose regulator.", 15, 12, 240.0, "Dual-action type 2 diabetes management"),
    ("Becosules Performance Capsules", "B-Complex (B1, B2, B6, B12) + Vitamin C + Zinc", "Pfizer India Ltd", "Vitamins & Immunity Boosters", "MED-BECO-020", "8901234567920", "Restores essential water-soluble B vitamins, treats mouth ulcers, and revives energy stamina.", 30, 5, 48.0, "B-complex deficiency and mouth ulcer healing"),
    ("Shelcal 500mg Tablet", "Elemental Calcium 500mg + Vitamin D3 250 IU", "Torrent Pharmaceuticals Ltd", "Vitamins & Immunity Boosters", "MED-SHEL-500", "8901234567921", "Naturally derived oyster shell calcium and cholecalciferol for bone mineral density and joint strength.", 25, 5, 118.0, "Osteoporosis, bone fractures, and calcium replenishment"),
    ("Zincovit Tablet", "Multivitamin + Multimineral + Grape Seed Extract", "Apex Laboratories Pvt Ltd", "Vitamins & Immunity Boosters", "MED-ZINC-015", "8901234567922", "Fortified nutritional supplement with zinc and powerful antioxidants protecting against cellular fatigue.", 30, 5, 105.0, "Immunity defense and post-infection recovery"),
    ("Revital H Daily Health Supplement (30 Capsules)", "Panax Ginseng + 10 Vitamins + 9 Minerals", "Sun Pharma Laboratories Ltd", "Vitamins & Immunity Boosters", "MED-REVI-030", "8901234567923", "Synergistic ginseng multivitamin formulation enhancing mental clarity, physical stamina, and vitality.", 15, 12, 295.0, "Daily stamina, physical vigor, and stress recovery"),
    ("Supradyn Daily Multivitamin Tablet", "12 Essential Vitamins + 5 Minerals + Trace Elements", "Bayer Pharmaceuticals India", "Vitamins & Immunity Boosters", "MED-SUPR-015", "8901234567924", "Daily energy booster tablets replenishing vital micro-nutrients to combat physical fatigue and lethargy.", 25, 5, 55.0, "Daily energy, stamina, and immune support"),
]

BATCHES = [
    ("Dolo 650mg Tablet", 0, "DOLO-B01-CRIT", 25, 60, 18.0, 32.0, 18, "active"),
    ("Dolo 650mg Tablet", 1, "DOLO-B02-WARN", 70, 100, 18.0, 32.0, 42, "active"),
    ("Dolo 650mg Tablet", 0, "DOLO-B03-FRESH", 150, 150, 17.5, 32.0, 320, "active"),
    # Paracetamol 500mg: crucial for Acceptance Tests T01, T06, T10
    ("Paracetamol 500mg", 0, "PARA-B001-CRIT", 20, 50, 12.0, 24.0, 15, "active"),
    ("Paracetamol 500mg", 1, "PARA-B002-WARN", 50, 100, 12.0, 24.0, 45, "active"),
    ("Paracetamol 500mg", 2, "PARA-B003-FRESH", 100, 100, 12.0, 24.0, 180, "active"),
    ("Augmentin 625 Duo Tablet", 1, "AUG-B01-CRIT", 12, 40, 120.0, 195.0, 22, "active"),
    ("Augmentin 625 Duo Tablet", 2, "AUG-B02-FRESH", 45, 50, 118.0, 195.0, 240, "active"),
    # Amoxicillin 500mg: crucial for Acceptance Test T02 (Expired batch)
    ("Amoxicillin 500mg", 1, "AMOX-B999-EXPIRED", 15, 15, 45.0, 85.0, -10, "expired"),
    ("Amoxicillin 500mg", 2, "AMOX-B001-FRESH", 40, 40, 45.0, 85.0, 200, "active"),
    ("Cetcip 10mg Tablet", 1, "CETC-B01-WARN", 35, 60, 22.0, 42.0, 52, "active"),
    ("Cetcip 10mg Tablet", 0, "CETC-B02-FRESH", 80, 80, 21.0, 42.0, 300, "active"),
    # Cetirizine 10mg: crucial for Acceptance Test T03 (Low stock: qty 5 <= reorder 10) and T07
    ("Cetirizine 10mg", 2, "CET-B001-LOW", 5, 40, 18.0, 35.0, 250, "active"),
    ("Pan-D Capsule", 3, "PAND-B01-WARN", 28, 50, 95.0, 168.0, 38, "active"),
    ("Pan-D Capsule", 0, "PAND-B02-FRESH", 90, 90, 92.0, 168.0, 280, "active"),
    ("Glycomet 500mg SR Tablet", 0, "GLYC-B01-FRESH", 140, 150, 28.0, 52.0, 360, "active"),
    ("Combiflam Tablet", 1, "COMB-B01-FRESH", 85, 100, 25.0, 48.0, 260, "active"),
    ("Limcee 500mg Chewable (Orange)", 3, "LIMC-B01-FRESH", 160, 200, 14.0, 26.5, 340, "active"),
    ("Crocin Advance 500mg Tablet", 0, "CROC-B001", 90, 100, 9.5, 18.0, 290, "active"),
    ("Volini Pain Relief Gel 30g", 0, "VOLI-B001", 40, 40, 52.0, 95.0, 310, "active"),
    ("Meftal-Spas Tablet", 2, "MEFT-B001", 75, 80, 24.0, 46.0, 270, "active"),
    ("Azithral 500mg Tablet", 1, "AZIT-B001", 45, 50, 72.0, 125.0, 220, "active"),
    ("Taxim-O 200mg Tablet", 3, "TAXI-B001", 55, 60, 62.0, 108.0, 230, "active"),
    ("Ciplox 500mg Tablet", 1, "CIPL-B001", 80, 80, 22.0, 42.0, 280, "active"),
    ("Allegra 120mg Tablet", 2, "ALLEG-B001", 35, 40, 115.0, 198.0, 260, "active"),
    ("Sinarest New Tablet", 0, "SINA-B001", 110, 120, 32.0, 62.0, 300, "active"),
    ("Benadryl Cough Syrup 100ml", 3, "BENA-B001", 50, 50, 68.0, 115.0, 240, "active"),
    ("Pantocid 40mg Tablet", 0, "PANT-B001", 65, 70, 50.0, 92.0, 290, "active"),
    ("Gelusil MPS Liquid (Mint Flavor) 200ml", 1, "GELU-B001", 40, 40, 72.0, 128.0, 320, "active"),
    ("Omez 20mg Capsule", 2, "OMEZ-B001", 95, 100, 30.0, 58.0, 330, "active"),
    ("Eno Regular Fruit Salt Sachet (5g)", 1, "ENO-B001", 200, 200, 4.8, 9.0, 350, "active"),
    ("Telma 40mg Tablet", 0, "TELM-B001", 70, 80, 60.0, 112.0, 270, "active"),
    ("Amlong 5mg Tablet", 2, "AMLO-B001", 85, 90, 24.0, 45.0, 280, "active"),
    ("Atorva 20mg Tablet", 1, "ATOR-B001", 60, 60, 75.0, 135.0, 290, "active"),
    ("Ecosprin 75mg Gastro-Resistant Tablet", 0, "ECOS-B001", 180, 200, 5.0, 9.5, 340, "active"),
    ("Januvia 100mg Tablet", 2, "JANU-B001", 30, 30, 220.0, 385.0, 250, "active"),
    ("Amaryl 1mg Tablet", 1, "AMAR-B001", 90, 90, 40.0, 74.0, 300, "active"),
    ("Galvus Met 50mg/500mg Tablet", 2, "GALV-B001", 60, 60, 145.0, 240.0, 310, "active"),
    ("Becosules Performance Capsules", 3, "BECO-B001", 130, 130, 28.0, 48.0, 360, "active"),
    ("Shelcal 500mg Tablet", 0, "SHEL-B001", 110, 110, 65.0, 118.0, 350, "active"),
    ("Zincovit Tablet", 1, "ZINC-B001", 100, 100, 58.0, 105.0, 340, "active"),
    ("Revital H Daily Health Supplement (30 Capsules)", 0, "REVI-B001", 55, 55, 170.0, 295.0, 320, "active"),
    ("Supradyn Daily Multivitamin Tablet", 2, "SUPR-B001", 125, 125, 30.0, 55.0, 360, "active"),
]


class Command(BaseCommand):
    help = "Seed database with Indian pharmaceutical catalogue and demo users."

    def handle(self, *args, **options):
        self.stdout.write("Starting PharmaCare Database Seeding...")

        # 1. Users
        created_users = []
        for name, email, pwd, role, phone in USERS:
            user = User.objects.filter(email=email).first()
            if not user:
                user = User.objects.create_user(
                    email=email,
                    password=pwd,
                    name=name,
                    role=role,
                    phone=phone,
                )
            else:
                user.name = name
                user.role = role
                user.phone = phone
                user.set_password(pwd)
                user.save()
            created_users.append(user)
        admin_user = created_users[0]
        self.stdout.write(f"  [OK] Seeded {len(created_users)} users.")

        # 2. Categories
        cat_map = {}
        for name, desc in CATEGORIES:
            cat, _ = Category.objects.get_or_create(name=name, defaults={"description": desc, "is_active": True})
            cat_map[name] = cat
        self.stdout.write(f"  [OK] Seeded {len(cat_map)} categories.")

        # 3. Suppliers
        suppliers = []
        for name, contact, email, phone, addr in SUPPLIERS:
            sup, _ = Supplier.objects.get_or_create(
                name=name,
                defaults={
                    "contact_person": contact,
                    "email": email,
                    "phone": phone,
                    "address": addr,
                    "is_active": True,
                },
            )
            suppliers.append(sup)
        self.stdout.write(f"  [OK] Seeded {len(suppliers)} suppliers.")

        # 4. Medicines
        med_map = {}
        for name, generic, mfr, cat_name, sku, barcode, desc, reorder, tax, price, use in MEDICINES:
            med, _ = Medicine.objects.get_or_create(
                name=name,
                defaults={
                    "generic_name": generic,
                    "manufacturer": mfr,
                    "category": cat_map.get(cat_name),
                    "category_name": cat_name,
                    "sku": sku,
                    "barcode": barcode,
                    "description": desc,
                    "reorder_level": reorder,
                    "tax_rate": tax,
                    "price": price,
                    "medical_use": use,
                    "status": "unarchived",
                    "is_active": True,
                },
            )
            med_map[name] = med
        self.stdout.write(f"  [OK] Seeded {len(med_map)} medicines.")

        # 5. Batches & Stock Movements
        now = timezone.now()
        seeded_batches = 0
        for med_name, sup_idx, batch_num, qty, init_qty, p_price, s_price, days, status in BATCHES:
            med = med_map.get(med_name)
            if not med:
                continue
            sup = suppliers[sup_idx % len(suppliers)]
            exp_date = now + timedelta(days=days)

            batch, created = Batch.objects.get_or_create(
                medicine=med,
                batch_number=batch_num,
                defaults={
                    "supplier": sup,
                    "quantity": qty,
                    "initial_quantity": init_qty,
                    "purchase_price": p_price,
                    "selling_price": s_price,
                    "expiry_date": exp_date,
                    "status": status,
                },
            )
            if not created:
                batch.quantity = qty
                batch.initial_quantity = init_qty
                batch.purchase_price = p_price
                batch.selling_price = s_price
                batch.expiry_date = exp_date
                batch.status = status
                batch.save()

            sync_medicine_quantity(med)

            StockMovement.objects.get_or_create(
                medicine=med,
                batch=batch,
                movement_type="PURCHASE",
                defaults={
                    "quantity": qty,
                    "balance_after": qty,
                    "reference_type": "Purchase",
                    "reason": f"Initial Pharma Stock Receipt (Batch {batch_num})",
                    "performed_by": admin_user,
                },
            )
            seeded_batches += 1

        self.stdout.write(f"  [OK] Seeded {seeded_batches} batches with stock movements.")

        AuditLog.objects.create(
            user=admin_user,
            user_name=admin_user.name,
            user_role=admin_user.role,
            action="SYSTEM_SEED",
            resource_type="System",
            details={
                "pharmacyName": "PharmaCare Chemist & Druggists (India)",
                "currency": "INR (₹)",
                "medicinesCount": len(med_map),
                "batchesCount": seeded_batches,
            },
        )
        self.stdout.write(self.style.SUCCESS("PharmaCare Seeding Completed Successfully!"))
