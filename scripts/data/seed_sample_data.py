#!/usr/bin/env python3
"""
Sample Data Seeding Script for AeroTurbine Solutions
Seeds the database with realistic aerospace supply chain data
"""

import argparse
import asyncio
import json
import random
import sys
import uuid
from datetime import datetime, timedelta
from pathlib import Path

from faker import Faker

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent.parent))

from src.data_models.schemas import (
    BOM,
    BOMComponent,
    InventoryItem,
    PurchaseOrder,
    PurchaseOrderItem,
    Supplier,
    WorkflowLog,
)
from src.services.cosmos_service import CosmosDBService


class SampleDataSeeder:
    def __init__(self, environment: str = "development"):
        self.environment = environment
        self.fake = Faker()
        self.cosmos_service = CosmosDBService()
        self.data = {
            "boms": [],
            "inventory": [],
            "suppliers": [],
            "purchase_orders": [],
            "workflow_logs": [],
        }

        # Aerospace-specific data
        self.materials = [
            "Titanium Alloy",
            "Nickel Superalloy",
            "Aluminum 7075",
            "Carbon Composite",
            "Inconel 718",
            "Stainless Steel 316",
            "Ceramic Matrix Composite",
            "Polymer Matrix Composite",
        ]

        self.components = [
            "Turbine Blade",
            "Compressor Vane",
            "Combustor Liner",
            "Fan Blade",
            "Nozzle Guide Vane",
            "Bearing Housing",
            "Shaft",
            "Seal",
            "Fastener",
            "Sensor Housing",
        ]

        self.aerospace_suppliers = [
            "Pratt & Whitney",
            "GE Aviation",
            "Rolls-Royce",
            "Safran",
            "MTU Aero Engines",
            "Honeywell Aerospace",
            "Spirit AeroSystems",
            "GKN Aerospace",
            "Meggitt",
            "Woodward",
            "Parker Aerospace",
        ]

    async def initialize(self):
        """Initialize the database connection"""
        print("🔌 Connecting to database...")
        await self.cosmos_service.initialize()
        print("✅ Database connected")

    async def seed_boms(self, count: int = 20):
        """Seed Bill of Materials"""
        print(f"📋 Seeding {count} BOMs...")

        products = [
            "CFM56-7B Engine",
            "LEAP-1A Engine",
            "GEnx-1B Engine",
            "Trent 1000 Engine",
            "PW1100G-JM Engine",
            "V2500 Engine",
            "APU 131-9",
            "Turboprop PT6",
            "Turboshaft T700",
        ]

        for i in range(count):
            bom_id = f"BOM-{1000 + i}"
            product = random.choice(products)

            # Create components
            num_components = random.randint(5, 15)
            components = []

            for j in range(num_components):
                component = BOMComponent(
                    id=f"COMP-{uuid.uuid4().hex[:8].upper()}",
                    name=random.choice(self.components),
                    material=random.choice(self.materials),
                    quantity=random.randint(1, 100),
                    unit_of_measure=random.choice(["each", "kg", "meter", "liter"]),
                    specifications={
                        "tolerance": f"±{random.uniform(0.01, 0.1):.3f} mm",
                        "surface_finish": f"Ra {random.uniform(0.4, 3.2):.1f}",
                        "coating": random.choice(
                            [
                                "None",
                                "Thermal Barrier",
                                "Anti-corrosion",
                                "Wear-resistant",
                            ]
                        ),
                        "heat_treatment": random.choice(
                            ["Solution Annealed", "Aged", "Stress Relieved"]
                        ),
                    },
                    criticality=random.choice(["Low", "Medium", "High", "Critical"]),
                    lead_time_days=random.randint(7, 120),
                    cost_per_unit=round(random.uniform(50, 5000), 2),
                )
                components.append(component)

            bom = BOM(
                id=bom_id,
                name=f"{product} BOM",
                product_id=product.replace(" ", "-").upper(),
                version=f"V{random.randint(1, 5)}.{random.randint(0, 9)}",
                status=random.choice(["Draft", "Approved", "Obsolete", "In Review"]),
                created_date=self.fake.date_time_this_year(),
                last_modified=datetime.now(),
                components=components,
                total_cost=sum(c.cost_per_unit * c.quantity for c in components),
                notes=f"BOM for {product} maintenance and overhaul",
                metadata={
                    "engine_family": product.split()[0],
                    "aircraft_applicable": random.choice(
                        ["B737", "A320", "B787", "A350"]
                    ),
                    "revision_history": f"Initial creation by {self.fake.name()}",
                },
            )

            self.data["boms"].append(bom)

            # Insert into database
            await self.cosmos_service.create_item("boms", bom.dict())

            if (i + 1) % 5 == 0:
                print(f"  Created {i + 1}/{count} BOMs")

        print(f"✅ Created {len(self.data['boms'])} BOMs")

    async def seed_inventory(self, count: int = 100):
        """Seed inventory items"""
        print(f"📦 Seeding {count} inventory items...")

        # Get some BOM components to reference
        bom_components = []
        for bom in self.data["boms"]:
            bom_components.extend(bom.components)

        for i in range(count):
            # Some items match BOM components, others are generic
            if bom_components and random.random() < 0.7:
                component = random.choice(bom_components)
                item_code = component.id
                item_name = component.name
                material = component.material
            else:
                item_code = f"INV-{uuid.uuid4().hex[:8].upper()}"
                item_name = random.choice(self.components)
                material = random.choice(self.materials)

            locations = [
                "Main Warehouse",
                "Production Line A",
                "Production Line B",
                "Quality Control",
                "Receiving Dock",
                "Tool Crib",
            ]

            inventory_item = InventoryItem(
                id=item_code,
                name=item_name,
                material=material,
                description=f"{material} {item_name} for aerospace applications",
                current_stock=random.randint(0, 500),
                minimum_stock=random.randint(10, 50),
                maximum_stock=random.randint(100, 1000),
                unit_of_measure=random.choice(["each", "kg", "meter", "set"]),
                unit_cost=round(random.uniform(10, 5000), 2),
                location=random.choice(locations),
                shelf_life_days=random.choice([None, 365, 730, 1095]),
                last_restocked=self.fake.date_time_this_year(),
                supplier_id=random.choice(self.aerospace_suppliers)[:3].upper()
                + str(random.randint(100, 999)),
                lead_time_days=random.randint(7, 60),
                quality_status=random.choice(
                    ["Pass", "Hold", "In Inspection", "Rejected"]
                ),
                batch_number=f"BATCH-{random.randint(1000, 9999)}",
                metadata={
                    "storage_temperature": random.choice(
                        ["Ambient", "Controlled", "Refrigerated"]
                    ),
                    "hazard_class": random.choice(
                        ["None", "Flammable", "Corrosive", "Toxic"]
                    ),
                    "shelf_location": f"Aisle {random.randint(1, 10)}-Shelf {random.randint(1, 5)}",
                },
            )

            self.data["inventory"].append(inventory_item)

            # Insert into database
            await self.cosmos_service.create_item("inventory", inventory_item.dict())

            if (i + 1) % 20 == 0:
                print(f"  Created {i + 1}/{count} inventory items")

        print(f"✅ Created {len(self.data['inventory'])} inventory items")

    async def seed_suppliers(self, count: int = 15):
        """Seed supplier data"""
        print(f"🏭 Seeding {count} suppliers...")

        supplier_types = [
            "OEM",
            "Tier 1",
            "Tier 2",
            "Material Supplier",
            "Service Provider",
        ]
        certifications = ["AS9100", "ISO 9001", "NADCAP", "FAA-PMA", "EASA"]

        for i, supplier_name in enumerate(self.aerospace_suppliers[:count]):
            supplier_id = f"SUP-{1000 + i}"

            # Generate performance metrics
            quality_score = round(random.uniform(80, 99), 1)
            delivery_score = round(random.uniform(75, 98), 1)
            cost_score = round(random.uniform(70, 95), 1)

            overall_score = round(
                (quality_score * 0.4 + delivery_score * 0.3 + cost_score * 0.3), 1
            )

            # Generate risk assessment
            risk_factors = []
            if random.random() < 0.3:
                risk_factors.append("Single Source")
            if random.random() < 0.2:
                risk_factors.append("Geopolitical Risk")
            if random.random() < 0.4:
                risk_factors.append("Long Lead Time")
            if random.random() < 0.1:
                risk_factors.append("Financial Instability")

            risk_level = "Low"
            if risk_factors:
                if len(risk_factors) > 2 or "Financial Instability" in risk_factors:
                    risk_level = "High"
                else:
                    risk_level = "Medium"

            supplier = Supplier(
                id=supplier_id,
                name=supplier_name,
                type=random.choice(supplier_types),
                contact={
                    "email": f"procurement@{supplier_name.lower().replace(' ', '').replace('&', '')}.com",
                    "phone": self.fake.phone_number(),
                    "address": self.fake.address(),
                },
                certifications=random.sample(certifications, random.randint(1, 3)),
                materials_provided=random.sample(self.materials, random.randint(1, 4)),
                components_provided=random.sample(
                    self.components, random.randint(2, 6)
                ),
                performance_metrics={
                    "quality_score": quality_score,
                    "delivery_score": delivery_score,
                    "cost_score": cost_score,
                    "overall_score": overall_score,
                    "on_time_delivery_rate": round(random.uniform(85, 99), 1),
                    "defect_rate_ppm": random.randint(10, 1000),
                },
                risk_assessment={
                    "risk_level": risk_level,
                    "risk_factors": risk_factors,
                    "mitigation_plan": (
                        "Regular audits and dual sourcing"
                        if risk_factors
                        else "None required"
                    ),
                },
                lead_time_days=random.randint(14, 90),
                minimum_order_quantity=random.choice([1, 10, 50, 100, 500]),
                payment_terms=random.choice(
                    ["Net 30", "Net 60", "50% Advance", "LC at Sight"]
                ),
                last_audit_date=self.fake.date_time_this_year(),
                audit_findings=random.choice(
                    ["None", "Minor NC", "Major NC", "Observation"]
                ),
                metadata={
                    "years_in_business": random.randint(5, 50),
                    "annual_revenue_millions": random.randint(10, 5000),
                    "number_of_employees": random.randint(50, 50000),
                },
            )

            self.data["suppliers"].append(supplier)

            # Insert into database
            await self.cosmos_service.create_item("suppliers", supplier.dict())

            print(f"  Created supplier: {supplier_name}")

        print(f"✅ Created {len(self.data['suppliers'])} suppliers")

    async def seed_purchase_orders(self, count: int = 30):
        """Seed purchase orders"""
        print(f"📄 Seeding {count} purchase orders...")

        _po_statuses = [
            "Draft",
            "Submitted",
            "Approved",
            "Ordered",
            "Shipped",
            "Delivered",
            "Closed",
        ]

        for i in range(count):
            po_id = f"PO-{2024000 + i}"

            # Select a supplier
            supplier = random.choice(self.data["suppliers"])

            # Create PO items
            num_items = random.randint(1, 8)
            po_items = []

            for j in range(num_items):
                # Sometimes reference inventory items, sometimes new items
                if self.data["inventory"] and random.random() < 0.6:
                    inventory_item = random.choice(self.data["inventory"])
                    item_name = inventory_item.name
                    material = inventory_item.material
                    unit_cost = inventory_item.unit_cost * random.uniform(
                        0.9, 1.2
                    )  # Slight variation
                else:
                    item_name = random.choice(self.components)
                    material = random.choice(self.materials)
                    unit_cost = round(random.uniform(100, 5000), 2)

                quantity = random.randint(1, 100)

                po_item = PurchaseOrderItem(
                    id=f"POI-{uuid.uuid4().hex[:8].upper()}",
                    item_code=f"ITEM-{random.randint(1000, 9999)}",
                    name=item_name,
                    material=material,
                    quantity=quantity,
                    unit_of_measure=random.choice(["each", "kg", "meter", "set"]),
                    unit_cost=unit_cost,
                    total_cost=quantity * unit_cost,
                    requested_delivery_date=datetime.now()
                    + timedelta(days=random.randint(30, 180)),
                    specifications={
                        "drawing_number": f"DRW-{random.randint(10000, 99999)}",
                        "revision": random.choice(["A", "B", "C", "D"]),
                        "special_requirements": random.choice(
                            [
                                "None",
                                "NDT Required",
                                "Source Inspection",
                                "Certification Required",
                            ]
                        ),
                    },
                )
                po_items.append(po_item)

            total_amount = sum(item.total_cost for item in po_items)

            # Determine status with realistic progression
            if i < count * 0.1:  # 10% Draft
                status = "Draft"
            elif i < count * 0.3:  # 20% Submitted
                status = "Submitted"
            elif i < count * 0.5:  # 20% Approved
                status = "Approved"
            elif i < count * 0.7:  # 20% Ordered
                status = "Ordered"
            elif i < count * 0.9:  # 20% Shipped/Delivered
                status = random.choice(["Shipped", "Delivered"])
            else:  # 10% Closed
                status = "Closed"

            po = PurchaseOrder(
                id=po_id,
                supplier_id=supplier.id,
                supplier_name=supplier.name,
                status=status,
                created_date=datetime.now() - timedelta(days=random.randint(1, 90)),
                items=po_items,
                total_amount=total_amount,
                currency="USD",
                terms_and_conditions=random.choice(
                    ["Standard Aerospace Terms", "Custom Agreement", "INCOTERMS 2020"]
                ),
                shipping_address=f"Plant {random.randint(1, 5)}, {self.fake.city()}",
                contact_person=self.fake.name(),
                approval_chain=[
                    {
                        "role": "Engineer",
                        "name": self.fake.name(),
                        "status": "Approved",
                    },
                    {
                        "role": "Manager",
                        "name": self.fake.name(),
                        "status": "Approved" if status != "Draft" else "Pending",
                    },
                    {
                        "role": "Procurement",
                        "name": self.fake.name(),
                        "status": (
                            "Approved"
                            if status
                            in ["Approved", "Ordered", "Shipped", "Delivered", "Closed"]
                            else "Pending"
                        ),
                    },
                ],
                metadata={
                    "project_code": f"PROJ-{random.randint(100, 999)}",
                    "cost_center": f"CC{random.randint(1000, 9999)}",
                    "priority": random.choice(["Routine", "Expedite", "Critical"]),
                    "change_order": random.choice([None, "CO-001", "CO-002"]),
                },
            )

            self.data["purchase_orders"].append(po)

            # Insert into database
            await self.cosmos_service.create_item("purchase_orders", po.dict())

            if (i + 1) % 10 == 0:
                print(f"  Created {i + 1}/{count} purchase orders")

        print(f"✅ Created {len(self.data['purchase_orders'])} purchase orders")

    async def seed_workflow_logs(self, count: int = 50):
        """Seed workflow execution logs"""
        print(f"📝 Seeding {count} workflow logs...")

        workflow_types = [
            "BOM Generation",
            "Inventory Check",
            "Supplier Analysis",
            "PO Creation",
            "Full Supply Chain",
            "Quality Validation",
        ]

        agents = [
            "bom_generator",
            "inventory_checker",
            "supplier_analyzer",
            "po_creator",
            "validator",
            "orchestrator",
        ]

        for i in range(count):
            workflow_id = f"WF-{uuid.uuid4().hex[:8].upper()}"
            workflow_type = random.choice(workflow_types)

            # Generate realistic start and end times
            start_time = datetime.now() - timedelta(
                days=random.randint(1, 30),
                hours=random.randint(1, 23),
                minutes=random.randint(1, 59),
            )

            duration_minutes = random.randint(1, 120)
            end_time = start_time + timedelta(minutes=duration_minutes)

            # Determine status based on time
            status_options = ["Completed", "Failed", "Timeout", "In Progress"]
            weights = (
                [0.7, 0.15, 0.1, 0.05] if end_time < datetime.now() else [0, 0, 0, 1]
            )
            status = random.choices(status_options, weights=weights)[0]

            # Generate steps
            num_steps = random.randint(3, 10)
            steps = []

            for step_num in range(num_steps):
                step_agent = random.choice(agents)
                step_start = start_time + timedelta(
                    minutes=step_num * duration_minutes / num_steps
                )
                step_duration = random.randint(5, duration_minutes * 60 // num_steps)
                step_end = step_start + timedelta(seconds=step_duration)

                step_status = (
                    "Completed"
                    if step_num < num_steps - 1 or status == "Completed"
                    else status
                )

                step = {
                    "step_number": step_num + 1,
                    "agent": step_agent,
                    "action": f"Process {workflow_type} step {step_num + 1}",
                    "start_time": step_start.isoformat(),
                    "end_time": step_end.isoformat(),
                    "duration_seconds": step_duration,
                    "status": step_status,
                    "input": {"task": f"Sample task for {workflow_type}"},
                    "output": {"result": f"Step {step_num + 1} completed successfully"},
                    "metrics": {
                        "tokens_used": random.randint(100, 5000),
                        "response_time_ms": random.randint(500, 5000),
                    },
                }
                steps.append(step)

            workflow_log = WorkflowLog(
                id=workflow_id,
                workflow_type=workflow_type,
                trigger_source=random.choice(["API", "Scheduled", "Manual", "Event"]),
                start_time=start_time,
                end_time=end_time,
                duration_seconds=duration_minutes * 60,
                status=status,
                initiating_user=random.choice(
                    ["system", "user@aeroturbine.com", "admin@aeroturbine.com"]
                ),
                input_data={"request": f"Process {workflow_type} workflow"},
                output_data={
                    "result": (
                        f"{workflow_type} completed"
                        if status == "Completed"
                        else f"{workflow_type} {status.lower()}"
                    )
                },
                steps=steps,
                error_message=(
                    None
                    if status == "Completed"
                    else random.choice(
                        [
                            "Timeout exceeded",
                            "Agent failure",
                            "Validation error",
                            "Resource unavailable",
                        ]
                    )
                ),
                metrics={
                    "total_tokens_used": sum(
                        step["metrics"]["tokens_used"] for step in steps
                    ),
                    "avg_response_time_ms": sum(
                        step["metrics"]["response_time_ms"] for step in steps
                    )
                    // num_steps,
                    "cost_estimate_usd": round(random.uniform(0.1, 10.0), 2),
                },
                metadata={
                    "environment": self.environment,
                    "version": "1.0.0",
                    "correlation_id": f"CID-{uuid.uuid4().hex[:16]}",
                },
            )

            self.data["workflow_logs"].append(workflow_log)

            # Insert into database
            await self.cosmos_service.create_item("workflow_logs", workflow_log.dict())

            if (i + 1) % 10 == 0:
                print(f"  Created {i + 1}/{count} workflow logs")

        print(f"✅ Created {len(self.data['workflow_logs'])} workflow logs")

    async def create_relationships(self):
        """Create relationships between seeded data"""
        print("🔗 Creating data relationships...")

        # Update BOMs with inventory references
        for bom in self.data["boms"]:
            for component in bom.components:
                # Find matching inventory item
                matching_items = [
                    item
                    for item in self.data["inventory"]
                    if item.name == component.name
                    and item.material == component.material
                ]

                if matching_items:
                    component.inventory_item_id = matching_items[0].id
                    component.available_stock = matching_items[0].current_stock

        # Update POs with supplier performance
        for po in self.data["purchase_orders"]:
            supplier = next(
                (s for s in self.data["suppliers"] if s.id == po.supplier_id), None
            )
            if supplier:
                po.supplier_performance_score = supplier.performance_metrics[
                    "overall_score"
                ]

        print("✅ Data relationships created")

    async def generate_summary_report(self):
        """Generate a summary report of seeded data"""
        print("\n" + "=" * 60)
        print("📊 SEEDED DATA SUMMARY")
        print("=" * 60)

        report = {
            "timestamp": datetime.now().isoformat(),
            "environment": self.environment,
            "summary": {
                "boms": len(self.data["boms"]),
                "inventory_items": len(self.data["inventory"]),
                "suppliers": len(self.data["suppliers"]),
                "purchase_orders": len(self.data["purchase_orders"]),
                "workflow_logs": len(self.data["workflow_logs"]),
            },
            "details": {},
        }

        # BOM Details
        if self.data["boms"]:
            total_components = sum(len(bom.components) for bom in self.data["boms"])
            avg_components = total_components / len(self.data["boms"])
            total_bom_cost = sum(bom.total_cost for bom in self.data["boms"])

            report["details"]["boms"] = {
                "total_components": total_components,
                "avg_components_per_bom": round(avg_components, 1),
                "total_bom_cost": round(total_bom_cost, 2),
                "status_distribution": {},
            }

            # Status distribution
            from collections import Counter

            statuses = [bom.status for bom in self.data["boms"]]
            report["details"]["boms"]["status_distribution"] = dict(Counter(statuses))

        # Inventory Details
        if self.data["inventory"]:
            total_stock_value = sum(
                item.current_stock * item.unit_cost for item in self.data["inventory"]
            )
            low_stock_items = sum(
                1
                for item in self.data["inventory"]
                if item.current_stock < item.minimum_stock
            )

            report["details"]["inventory"] = {
                "total_stock_value": round(total_stock_value, 2),
                "low_stock_items": low_stock_items,
                "avg_unit_cost": round(
                    sum(item.unit_cost for item in self.data["inventory"])
                    / len(self.data["inventory"]),
                    2,
                ),
            }

        # Supplier Details
        if self.data["suppliers"]:
            avg_score = sum(
                s.performance_metrics["overall_score"] for s in self.data["suppliers"]
            ) / len(self.data["suppliers"])
            high_risk_suppliers = sum(
                1
                for s in self.data["suppliers"]
                if s.risk_assessment["risk_level"] == "High"
            )

            report["details"]["suppliers"] = {
                "avg_performance_score": round(avg_score, 1),
                "high_risk_suppliers": high_risk_suppliers,
                "certification_distribution": {},
            }

            # Count certifications
            cert_counts = {}
            for supplier in self.data["suppliers"]:
                for cert in supplier.certifications:
                    cert_counts[cert] = cert_counts.get(cert, 0) + 1
            report["details"]["suppliers"]["certification_distribution"] = cert_counts

        # Purchase Order Details
        if self.data["purchase_orders"]:
            total_po_value = sum(po.total_amount for po in self.data["purchase_orders"])
            status_dist = {}
            for po in self.data["purchase_orders"]:
                status_dist[po.status] = status_dist.get(po.status, 0) + 1

            report["details"]["purchase_orders"] = {
                "total_po_value": round(total_po_value, 2),
                "status_distribution": status_dist,
                "avg_po_value": round(
                    total_po_value / len(self.data["purchase_orders"]), 2
                ),
            }

        # Save report
        reports_dir = Path(__file__).parent.parent.parent / "logs/data_seeding"
        reports_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_file = reports_dir / f"seeding_report_{timestamp}.json"

        with open(report_file, "w") as f:
            json.dump(report, f, indent=2)

        # Print summary
        print("\n📋 Summary:")
        print(f"  📋 BOMs: {report['summary']['boms']}")
        print(f"  📦 Inventory Items: {report['summary']['inventory_items']}")
        print(f"  🏭 Suppliers: {report['summary']['suppliers']}")
        print(f"  📄 Purchase Orders: {report['summary']['purchase_orders']}")
        print(f"  📝 Workflow Logs: {report['summary']['workflow_logs']}")

        if "boms" in report["details"]:
            print("\n📋 BOM Details:")
            print(
                f"  Total Components: {report['details']['boms']['total_components']}"
            )
            print(
                f"  Average per BOM: {report['details']['boms']['avg_components_per_bom']:.1f}"
            )
            print(
                f"  Total BOM Cost: ${report['details']['boms']['total_bom_cost']:,.2f}"
            )

        if "inventory" in report["details"]:
            print("\n📦 Inventory Details:")
            print(
                f"  Total Stock Value: ${report['details']['inventory']['total_stock_value']:,.2f}"
            )
            print(
                f"  Low Stock Items: {report['details']['inventory']['low_stock_items']}"
            )

        if "suppliers" in report["details"]:
            print("\n🏭 Supplier Details:")
            print(
                f"  Average Performance Score: {report['details']['suppliers']['avg_performance_score']}/100"
            )
            print(
                f"  High Risk Suppliers: {report['details']['suppliers']['high_risk_suppliers']}"
            )

        if "purchase_orders" in report["details"]:
            print("\n📄 Purchase Order Details:")
            print(
                f"  Total PO Value: ${report['details']['purchase_orders']['total_po_value']:,.2f}"
            )

        print(f"\n💾 Report saved to: {report_file}")
        print("\n" + "=" * 60)

        return report

    async def clear_existing_data(self, confirm: bool = False):
        """Clear existing data (use with caution!)"""
        if not confirm:
            print("⚠️  This will delete all existing data!")
            response = input("Are you sure? (yes/no): ")
            if response.lower() != "yes":
                print("Data clearing cancelled")
                return

        print("🧹 Clearing existing data...")

        containers = [
            "boms",
            "inventory",
            "suppliers",
            "purchase_orders",
            "workflow_logs",
        ]

        for container in containers:
            try:
                # Query all items
                items = await self.cosmos_service.query_items(
                    container, query="SELECT * FROM c"
                )

                # Delete each item
                for item in items:
                    await self.cosmos_service.delete_item(container, item["id"])

                print(f"  Cleared {len(items)} items from {container}")

            except Exception as e:
                print(f"  Error clearing {container}: {str(e)}")

        print("✅ Existing data cleared")

    async def run_full_seeding(self, clear_existing: bool = False):
        """Run complete data seeding process"""
        print("🌱 Starting AeroTurbine Solutions Data Seeding")
        print("=" * 60)

        try:
            # Initialize connection
            await self.initialize()

            # Clear existing data if requested
            if clear_existing:
                await self.clear_existing_data(confirm=True)

            # Seed data in order (respecting dependencies)
            await self.seed_suppliers(10)
            await self.seed_boms(15)
            await self.seed_inventory(80)
            await self.seed_purchase_orders(25)
            await self.seed_workflow_logs(40)

            # Create relationships
            await self.create_relationships()

            # Generate summary
            await self.generate_summary_report()

            print("\n🎉 Data seeding completed successfully!")
            print("\nNext steps:")
            print("1. Test the API: python -m scripts.monitoring.health_check")
            print(
                "2. Run a sample workflow: python examples/sample_workflows/test_bom_generation.py"
            )
            print(
                "3. Monitor performance: python -m scripts.monitoring.performance_monitor --single-run"
            )

        except Exception as e:
            print(f"\n❌ Data seeding failed: {str(e)}")
            import traceback

            traceback.print_exc()
            sys.exit(1)


async def main():
    parser = argparse.ArgumentParser(
        description="Seed sample data for AeroTurbine Solutions"
    )
    parser.add_argument(
        "--environment",
        choices=["development", "testing", "staging"],
        default="development",
        help="Target environment",
    )
    parser.add_argument(
        "--clear", action="store_true", help="Clear existing data before seeding"
    )
    parser.add_argument(
        "--component",
        choices=["all", "boms", "inventory", "suppliers", "pos", "logs"],
        default="all",
        help="Specific component to seed",
    )
    parser.add_argument(
        "--count",
        type=int,
        default=None,
        help="Number of items to seed (overrides defaults)",
    )

    args = parser.parse_args()

    seeder = SampleDataSeeder(args.environment)

    try:
        await seeder.initialize()

        if args.component == "all":
            await seeder.run_full_seeding(args.clear)
        else:
            # Seed specific component
            if args.clear:
                await seeder.clear_existing_data(confirm=True)

            count = (
                args.count
                or {
                    "boms": 20,
                    "inventory": 100,
                    "suppliers": 15,
                    "pos": 30,
                    "logs": 50,
                }[args.component]
            )

            seeding_methods = {
                "boms": seeder.seed_boms,
                "inventory": seeder.seed_inventory,
                "suppliers": seeder.seed_suppliers,
                "pos": seeder.seed_purchase_orders,
                "logs": seeder.seed_workflow_logs,
            }

            method = seeding_methods.get(args.component)
            if method:
                await method(count)
                print(
                    f"\n✅ {args.component.replace('pos', 'purchase orders').title()} seeding completed"
                )
            else:
                print(f"❌ Unknown component: {args.component}")

    except Exception as e:
        print(f"❌ Error: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
