"""
Grand Line Cloud (GLC) - Learn AWS Through One Piece!
=====================================================
An interactive app that maps AWS services to One Piece concepts,
with working simulations so you can actually "use" them.
"""

import os
import json
import uuid
import time
import hashlib
import threading
from datetime import datetime, timedelta
from functools import wraps
from flask import Flask, render_template, request, jsonify, session

app = Flask(__name__)
app.secret_key = os.urandom(24)

# ============================================================
# IN-MEMORY STORAGE (Simulates AWS backends)
# ============================================================

# S3 - Treasure Vault Storage
treasure_vaults = {}  # {vault_name: {objects}}

# EC2 - Crew Members (Compute Instances)
crew_instances = {}

# DynamoDB - Poneglyph Database
poneglyph_tables = {}

# Lambda - Devil Fruit Powers
devil_fruit_functions = {}

# SQS - Den Den Mushi Message Queue
den_den_mushi_queues = {}

# SNS - Den Den Mushi Broadcast Topics
broadcast_topics = {}

# IAM - Crew Roles
crew_roles = {
    "captain": {
        "name": "Captain",
        "one_piece": "Monkey D. Luffy",
        "permissions": ["*"],
        "description": "Full access to everything. Like Luffy, the Captain calls the shots."
    },
    "navigator": {
        "name": "Navigator",
        "one_piece": "Nami",
        "permissions": ["route53:*", "vpc:*", "elb:*"],
        "description": "Controls networking & routing. Nami navigates the seas, Route53 navigates the internet."
    },
    "shipwright": {
        "name": "Shipwright",
        "one_piece": "Franky",
        "permissions": ["cloudformation:*", "ec2:create", "ec2:terminate"],
        "description": "Builds and manages infrastructure. Franky built the Thousand Sunny!"
    },
    "doctor": {
        "name": "Doctor",
        "one_piece": "Tony Tony Chopper",
        "permissions": ["cloudwatch:*", "sns:*"],
        "description": "Monitors health & sends alerts. Chopper keeps the crew healthy!"
    },
    "archaeologist": {
        "name": "Archaeologist",
        "one_piece": "Nico Robin",
        "permissions": ["dynamodb:*", "s3:read"],
        "description": "Reads and manages data. Robin reads Poneglyphs, the ancient databases!"
    },
    "cook": {
        "name": "Cook",
        "one_piece": "Sanji",
        "permissions": ["lambda:*", "apigateway:*"],
        "description": "Serves functions on demand. Sanji serves meals, Lambda serves compute!"
    },
    "sniper": {
        "name": "Sniper",
        "one_piece": "Usopp",
        "permissions": ["s3:*"],
        "description": "Long-range storage specialist. Usopp's precision = S3's durability!"
    },
    "swordsman": {
        "name": "Swordsman",
        "one_piece": "Roronoa Zoro",
        "permissions": ["security:*", "waf:*"],
        "description": "Security & defense. Zoro protects the crew, Security Groups protect your resources!"
    },
    "musician": {
        "name": "Musician",
        "one_piece": "Brook",
        "permissions": ["sqs:*", "sns:*"],
        "description": "Messaging & communication. Brook's music reaches everyone, like SNS notifications!"
    }
}

# CloudWatch - Observation Haki Logs
observation_haki_logs = []

# Auto Scaling Groups - Gear System
gear_groups = {}

# VPC - Ship Networks
ship_networks = {}

# Route 53 - Log Pose DNS
log_pose_records = {}


def log_event(service, action, details):
    """CloudWatch-style logging using Observation Haki"""
    event = {
        "timestamp": datetime.now().isoformat(),
        "service": service,
        "action": action,
        "details": details,
        "id": str(uuid.uuid4())[:8]
    }
    observation_haki_logs.append(event)
    if len(observation_haki_logs) > 500:
        observation_haki_logs.pop(0)
    return event


# ============================================================
# AWS SERVICE EXPLANATIONS (One Piece Mapping)
# ============================================================

SERVICE_MAP = {
    "ec2": {
        "aws_name": "EC2 (Elastic Compute Cloud)",
        "op_name": "Crew Members (Nakama Compute)",
        "icon": "anchor",
        "color": "#e74c3c",
        "aws_explanation": "Virtual servers in the cloud. You can launch instances of different sizes and types to run your applications.",
        "op_explanation": "Each crew member is like an EC2 instance! They have different abilities (instance types) and power levels (instance sizes). Luffy is like a powerful c5.4xlarge, while a regular Marine is a t2.micro.",
        "analogy_details": [
            {"aws": "Instance Types (t2, m5, c5)", "op": "Crew roles - Fighter, Navigator, Cook (different specializations)"},
            {"aws": "Instance Sizes (micro, small, xlarge)", "op": "Power levels - Base form, Gear 2nd, Gear 4th, Gear 5th"},
            {"aws": "AMI (Machine Image)", "op": "Wanted Poster - A snapshot/template of a pirate's abilities"},
            {"aws": "Start/Stop Instance", "op": "Crew member waking up / sleeping"},
            {"aws": "Terminate Instance", "op": "Crew member leaving the ship (goodbye!)"},
            {"aws": "Security Group", "op": "Haki barrier - Controls what attacks get through"},
        ]
    },
    "s3": {
        "aws_name": "S3 (Simple Storage Service)",
        "op_name": "Treasure Vault (Beli Storage)",
        "icon": "gem",
        "color": "#f39c12",
        "aws_explanation": "Object storage service offering scalability, availability, and durability. Store and retrieve any amount of data.",
        "op_explanation": "S3 is like the treasure rooms on each island! Each bucket is a treasure vault, and each object is a piece of treasure. Just like how pirates store their loot in secure locations, S3 stores your data with 99.999999999% durability!",
        "analogy_details": [
            {"aws": "Bucket", "op": "Treasure Vault on an island"},
            {"aws": "Object/File", "op": "Individual treasure (Gold, Jewels, Maps)"},
            {"aws": "Storage Classes (Standard, IA, Glacier)", "op": "Active treasure chest → Hidden cave → Buried underground on a forgotten island"},
            {"aws": "Versioning", "op": "Keeping copies of treasure maps as you update them"},
            {"aws": "Bucket Policy", "op": "Who's allowed to access the treasure vault"},
            {"aws": "Pre-signed URL", "op": "Temporary treasure map that expires"},
        ]
    },
    "lambda": {
        "aws_name": "Lambda (Serverless Compute)",
        "op_name": "Devil Fruit Powers (Akuma no Mi)",
        "icon": "bolt",
        "color": "#9b59b6",
        "aws_explanation": "Run code without provisioning servers. Pay only for the compute time you consume. Triggered by events.",
        "op_explanation": "Lambda is like Devil Fruit powers! Each function is a Devil Fruit ability that activates when triggered. You don't need to maintain a body (server) - the power just works when called! Luffy's Gomu Gomu no Mi stretches on demand, just like Lambda scales automatically.",
        "analogy_details": [
            {"aws": "Lambda Function", "op": "A specific Devil Fruit power"},
            {"aws": "Event Trigger", "op": "The moment you activate your Devil Fruit ability"},
            {"aws": "Cold Start", "op": "First time using a Devil Fruit power (takes a moment to activate)"},
            {"aws": "Warm Start", "op": "Using the power again quickly (already warmed up!)"},
            {"aws": "Timeout (max 15 min)", "op": "Devil Fruit abilities have time limits in battle"},
            {"aws": "Layers", "op": "Combining Haki with Devil Fruit for enhanced power"},
        ]
    },
    "dynamodb": {
        "aws_name": "DynamoDB (NoSQL Database)",
        "op_name": "Poneglyphs (Ancient Database)",
        "icon": "database",
        "color": "#1abc9c",
        "aws_explanation": "Fast, flexible NoSQL database service for single-digit millisecond performance at any scale.",
        "op_explanation": "DynamoDB is like the Poneglyphs! These ancient stone tablets store crucial data (the True History) in a structured but flexible format. Each Poneglyph has a key (location) and data (historical records). Just like DynamoDB, Poneglyphs are virtually indestructible and incredibly durable!",
        "analogy_details": [
            {"aws": "Table", "op": "A set of Poneglyphs on an island"},
            {"aws": "Partition Key", "op": "The island where the Poneglyph is located"},
            {"aws": "Sort Key", "op": "The specific location on the island"},
            {"aws": "Item", "op": "One Poneglyph stone with inscriptions"},
            {"aws": "Read/Write Capacity", "op": "How fast Robin can read/write the ancient text"},
            {"aws": "Global Secondary Index", "op": "Robin's notebook cross-referencing Poneglyph locations"},
        ]
    },
    "vpc": {
        "aws_name": "VPC (Virtual Private Cloud)",
        "op_name": "Pirate Ship (Thousand Sunny)",
        "icon": "ship",
        "color": "#3498db",
        "aws_explanation": "Isolated virtual network where you launch AWS resources. You control the network configuration.",
        "op_explanation": "Your VPC is your pirate ship! The Thousand Sunny is the Straw Hats' isolated network. It has different rooms (subnets), doors (security groups), and the helm controls who comes aboard. Just like a VPC isolates your cloud resources, the ship isolates the crew from the dangerous seas!",
        "analogy_details": [
            {"aws": "VPC", "op": "The entire ship (Thousand Sunny)"},
            {"aws": "Subnet", "op": "Rooms on the ship (Kitchen, Library, Infirmary)"},
            {"aws": "Public Subnet", "op": "The deck (visible to other ships)"},
            {"aws": "Private Subnet", "op": "Below deck rooms (hidden from outsiders)"},
            {"aws": "Internet Gateway", "op": "The ship's gangplank connecting to the dock"},
            {"aws": "NAT Gateway", "op": "Sending a small boat to shore while ship stays hidden"},
            {"aws": "Route Table", "op": "The ship's navigation chart"},
            {"aws": "Network ACL", "op": "The ship's outer hull defense"},
            {"aws": "Security Group", "op": "Guards at each room's door"},
        ]
    },
    "iam": {
        "aws_name": "IAM (Identity & Access Management)",
        "op_name": "Crew Roles (Nakama Permissions)",
        "icon": "users",
        "color": "#e67e22",
        "aws_explanation": "Manage access to AWS services and resources securely. Create users, groups, and permissions.",
        "op_explanation": "IAM is like the crew role system on the Thousand Sunny! Each crew member has a specific role with specific permissions. Luffy (Captain/Root) has full access, Nami (Navigator) controls routing, Sanji (Cook) manages the kitchen (Lambda functions). You wouldn't let Zoro navigate (he'd get lost!), just like you shouldn't give unnecessary permissions!",
        "analogy_details": [
            {"aws": "IAM User", "op": "A crew member with their own identity"},
            {"aws": "IAM Role", "op": "The crew position (Captain, Navigator, Cook)"},
            {"aws": "IAM Policy", "op": "The specific duties each role can perform"},
            {"aws": "Root Account", "op": "Gol D. Roger (King of Pirates - ultimate access)"},
            {"aws": "MFA", "op": "Vivre Card (a second factor to prove identity)"},
            {"aws": "Least Privilege", "op": "Don't let Zoro navigate! Only give needed permissions"},
        ]
    },
    "route53": {
        "aws_name": "Route 53 (DNS Service)",
        "op_name": "Log Pose (Navigation DNS)",
        "icon": "compass",
        "color": "#2ecc71",
        "aws_explanation": "Scalable Domain Name System (DNS) web service. Translates domain names to IP addresses.",
        "op_explanation": "Route 53 is the Log Pose of AWS! Just like a Log Pose points to the next island (translating island names to coordinates), Route 53 translates domain names (like onepiece.com) to IP addresses. The Eternal Pose is like a static DNS record - always pointing to the same destination!",
        "analogy_details": [
            {"aws": "DNS Record", "op": "A Log Pose needle pointing to an island"},
            {"aws": "A Record", "op": "Direct coordinates to an island"},
            {"aws": "CNAME", "op": "\"Go to the same island as this other Log Pose\""},
            {"aws": "Hosted Zone", "op": "The Grand Line (a collection of destinations)"},
            {"aws": "Health Check", "op": "Checking if the island still exists (not sunk)"},
            {"aws": "Routing Policy", "op": "Choosing which path through the Grand Line to take"},
        ]
    },
    "sqs": {
        "aws_name": "SQS (Simple Queue Service)",
        "op_name": "Den Den Mushi Queue (Message Snails)",
        "icon": "comment-dots",
        "color": "#e91e63",
        "aws_explanation": "Fully managed message queuing service. Decouple and scale microservices and distributed systems.",
        "op_explanation": "SQS is like a line of Den Den Mushi (transponder snails) holding messages! When Luffy shouts an order, it goes into the queue. Each crew member picks up messages one at a time. If someone is busy fighting, the message waits in the snail until they're ready. No message is ever lost!",
        "analogy_details": [
            {"aws": "Queue", "op": "A line of Den Den Mushi waiting to deliver messages"},
            {"aws": "Message", "op": "An order/command stored in a snail"},
            {"aws": "Producer", "op": "The person shouting the order (Luffy giving commands)"},
            {"aws": "Consumer", "op": "The crew member picking up the message"},
            {"aws": "Visibility Timeout", "op": "The snail hiding the message while someone processes it"},
            {"aws": "Dead Letter Queue", "op": "Messages that nobody could handle go to Impel Down"},
        ]
    },
    "sns": {
        "aws_name": "SNS (Simple Notification Service)",
        "op_name": "Broadcast Den Den Mushi",
        "icon": "broadcast-tower",
        "color": "#ff5722",
        "aws_explanation": "Pub/sub messaging service for A2A and A2P communication. Send notifications to multiple subscribers.",
        "op_explanation": "SNS is like the Broadcast Den Den Mushi used by the Marines and the News Coo! When Big News Morgans publishes breaking news, EVERYONE subscribed gets it simultaneously. It's pub/sub - publish once, deliver to all subscribers. Sengoku broadcasting to all Marine bases = SNS topic with multiple subscribers!",
        "analogy_details": [
            {"aws": "Topic", "op": "A broadcast channel (Marine HQ announcements)"},
            {"aws": "Publisher", "op": "Big News Morgans / Sengoku (sends the message)"},
            {"aws": "Subscriber", "op": "Marine bases / Pirates listening in"},
            {"aws": "Subscription Filter", "op": "Only receiving bounty updates above 100M beli"},
            {"aws": "Fan-out Pattern", "op": "News Coo delivering newspapers to every island"},
        ]
    },
    "cloudwatch": {
        "aws_name": "CloudWatch (Monitoring)",
        "op_name": "Observation Haki (Kenbunshoku)",
        "icon": "eye",
        "color": "#00bcd4",
        "aws_explanation": "Monitoring and observability service. Collect metrics, logs, and set alarms.",
        "op_explanation": "CloudWatch is Observation Haki! Just like Katakuri can see slightly into the future and sense everything around him, CloudWatch monitors all your AWS resources. It sees CPU usage (power levels), detects anomalies (enemy attacks), and triggers alarms when thresholds are breached!",
        "analogy_details": [
            {"aws": "Metrics", "op": "Sensing crew members' power levels and stamina"},
            {"aws": "Alarms", "op": "Haki warning of incoming danger"},
            {"aws": "Logs", "op": "Ship's log recording everything that happens"},
            {"aws": "Dashboard", "op": "The observation deck on the Thousand Sunny"},
            {"aws": "Events/EventBridge", "op": "Automatically reacting when danger is sensed"},
        ]
    },
    "elb": {
        "aws_name": "ELB (Elastic Load Balancer)",
        "op_name": "Luffy's Command Distribution",
        "icon": "balance-scale",
        "color": "#795548",
        "aws_explanation": "Automatically distributes incoming traffic across multiple targets like EC2 instances.",
        "op_explanation": "ELB is like how Luffy distributes enemies among the crew! When a horde of enemies attacks, Luffy doesn't fight them all - he sends some to Zoro, some to Sanji, some to the others. Load balancing ensures no single crew member is overwhelmed while others are idle!",
        "analogy_details": [
            {"aws": "Load Balancer", "op": "Luffy directing enemies to different crew members"},
            {"aws": "Target Group", "op": "The available fighters in the crew"},
            {"aws": "Health Check", "op": "Checking if a crew member is still standing"},
            {"aws": "Sticky Sessions", "op": "Assigning a specific enemy to one fighter"},
        ]
    },
    "cloudformation": {
        "aws_name": "CloudFormation (IaC)",
        "op_name": "Ship Blueprints (Franky's Plans)",
        "icon": "drafting-compass",
        "color": "#607d8b",
        "aws_explanation": "Infrastructure as Code. Define cloud resources in template files and deploy them consistently.",
        "op_explanation": "CloudFormation is Franky's ship blueprints! Just like Franky designed the Thousand Sunny from detailed blueprints, CloudFormation lets you define your entire infrastructure in code. Need another ship (environment)? Just use the same blueprint! Franky doesn't build from memory - he follows the SUPER blueprint!",
        "analogy_details": [
            {"aws": "Template", "op": "Franky's detailed ship blueprint"},
            {"aws": "Stack", "op": "A fully built ship from the blueprint"},
            {"aws": "Resources", "op": "Individual ship components (mast, hull, cannon)"},
            {"aws": "Parameters", "op": "Customization options (ship size, wood type)"},
            {"aws": "Outputs", "op": "Ship stats after construction (speed, capacity)"},
            {"aws": "Rollback", "op": "Tearing down a failed ship and rebuilding"},
        ]
    },
    "autoscaling": {
        "aws_name": "Auto Scaling",
        "op_name": "Luffy's Gear System",
        "icon": "expand-arrows-alt",
        "color": "#ff9800",
        "aws_explanation": "Automatically adjust capacity to maintain performance and minimize costs.",
        "op_explanation": "Auto Scaling is Luffy's Gear System! When the enemy (traffic) is weak, base form (minimum instances) is enough. As enemies get stronger, Gear 2nd kicks in (scale up). For boss fights, Gear 4th or 5th (maximum capacity)! When the fight ends, Luffy powers down (scale in) to conserve energy (costs)!",
        "analogy_details": [
            {"aws": "Min Capacity", "op": "Base Luffy (normal form)"},
            {"aws": "Max Capacity", "op": "Gear 5th (Nika form - maximum power)"},
            {"aws": "Desired Capacity", "op": "Current Gear level"},
            {"aws": "Scale Out", "op": "Shifting to a higher Gear"},
            {"aws": "Scale In", "op": "Powering back down after the fight"},
            {"aws": "Scaling Policy", "op": "Rules for when to shift Gears"},
        ]
    },
}


# ============================================================
# ROUTES
# ============================================================

@app.route("/")
def index():
    return render_template("index.html", services=SERVICE_MAP)


@app.route("/service/<service_id>")
def service_detail(service_id):
    if service_id not in SERVICE_MAP:
        return "Service not found on the Grand Line!", 404
    return render_template(
        "service.html",
        service_id=service_id,
        service=SERVICE_MAP[service_id],
        all_services=SERVICE_MAP,
    )


@app.route("/playground")
def playground():
    return render_template("playground.html", services=SERVICE_MAP)


# ============================================================
# API ENDPOINTS - Working AWS Simulations
# ============================================================

# --- S3 (Treasure Vault) ---
@app.route("/api/s3/create-bucket", methods=["POST"])
def s3_create_bucket():
    data = request.json
    name = data.get("bucket_name", "").strip()
    if not name:
        return jsonify({"error": "Treasure vault needs a name!"}), 400
    if name in treasure_vaults:
        return jsonify({"error": f"Treasure vault '{name}' already exists!"}), 409
    treasure_vaults[name] = {"objects": {}, "created": datetime.now().isoformat()}
    log_event("S3-TreasureVault", "CreateBucket", f"Created vault: {name}")
    return jsonify({"message": f"Treasure vault '{name}' created!", "vault": name})


@app.route("/api/s3/list-buckets")
def s3_list_buckets():
    buckets = [
        {"name": k, "created": v["created"], "object_count": len(v["objects"])}
        for k, v in treasure_vaults.items()
    ]
    return jsonify({"vaults": buckets})


@app.route("/api/s3/put-object", methods=["POST"])
def s3_put_object():
    data = request.json
    bucket = data.get("bucket_name", "")
    key = data.get("key", "")
    content = data.get("content", "")
    if bucket not in treasure_vaults:
        return jsonify({"error": f"Vault '{bucket}' not found!"}), 404
    treasure_vaults[bucket]["objects"][key] = {
        "content": content,
        "size": len(content),
        "last_modified": datetime.now().isoformat(),
        "etag": hashlib.md5(content.encode()).hexdigest(),
    }
    log_event("S3-TreasureVault", "PutObject", f"Stored treasure '{key}' in vault '{bucket}'")
    return jsonify({"message": f"Treasure '{key}' stored in vault '{bucket}'!"})


@app.route("/api/s3/get-object")
def s3_get_object():
    bucket = request.args.get("bucket_name", "")
    key = request.args.get("key", "")
    if bucket not in treasure_vaults:
        return jsonify({"error": f"Vault '{bucket}' not found!"}), 404
    if key not in treasure_vaults[bucket]["objects"]:
        return jsonify({"error": f"Treasure '{key}' not found in vault!"}), 404
    obj = treasure_vaults[bucket]["objects"][key]
    return jsonify({"key": key, "content": obj["content"], "metadata": obj})


@app.route("/api/s3/list-objects")
def s3_list_objects():
    bucket = request.args.get("bucket_name", "")
    if bucket not in treasure_vaults:
        return jsonify({"error": f"Vault '{bucket}' not found!"}), 404
    objects = [
        {"key": k, "size": v["size"], "last_modified": v["last_modified"]}
        for k, v in treasure_vaults[bucket]["objects"].items()
    ]
    return jsonify({"objects": objects})


@app.route("/api/s3/delete-object", methods=["DELETE"])
def s3_delete_object():
    data = request.json
    bucket = data.get("bucket_name", "")
    key = data.get("key", "")
    if bucket not in treasure_vaults:
        return jsonify({"error": f"Vault '{bucket}' not found!"}), 404
    if key not in treasure_vaults[bucket]["objects"]:
        return jsonify({"error": f"Treasure '{key}' not found!"}), 404
    del treasure_vaults[bucket]["objects"][key]
    log_event("S3-TreasureVault", "DeleteObject", f"Removed treasure '{key}' from vault '{bucket}'")
    return jsonify({"message": f"Treasure '{key}' removed from vault '{bucket}'!"})


# --- EC2 (Crew Members) ---
INSTANCE_TYPES = {
    "t2.micro": {"name": "Cabin Boy", "power": 1, "op_char": "Coby (pre-training)"},
    "t2.small": {"name": "Recruit", "power": 2, "op_char": "Helmeppo"},
    "t2.medium": {"name": "Marine Soldier", "power": 3, "op_char": "Regular Marine"},
    "m5.large": {"name": "Marine Officer", "power": 5, "op_char": "Captain Smoker"},
    "c5.xlarge": {"name": "Supernova", "power": 8, "op_char": "Trafalgar Law"},
    "c5.2xlarge": {"name": "Warlord", "power": 12, "op_char": "Dracule Mihawk"},
    "r5.xlarge": {"name": "Yonko Commander", "power": 15, "op_char": "Katakuri"},
    "c5.4xlarge": {"name": "Yonko", "power": 20, "op_char": "Kaido"},
    "x1.16xlarge": {"name": "Pirate King", "power": 25, "op_char": "Gol D. Roger"},
}


@app.route("/api/ec2/launch", methods=["POST"])
def ec2_launch():
    data = request.json
    instance_type = data.get("instance_type", "t2.micro")
    name = data.get("name", f"crew-{uuid.uuid4().hex[:6]}")
    if instance_type not in INSTANCE_TYPES:
        return jsonify({"error": f"Unknown crew type: {instance_type}"}), 400
    instance_id = f"i-{uuid.uuid4().hex[:12]}"
    type_info = INSTANCE_TYPES[instance_type]
    crew_instances[instance_id] = {
        "id": instance_id,
        "name": name,
        "type": instance_type,
        "type_name": type_info["name"],
        "power": type_info["power"],
        "op_character": type_info["op_char"],
        "state": "running",
        "launched": datetime.now().isoformat(),
        "cpu_usage": 0,
    }
    log_event("EC2-Crew", "LaunchInstance", f"Recruited {type_info['name']} '{name}' ({instance_id})")
    return jsonify({
        "message": f"Crew member '{name}' recruited! Type: {type_info['name']} (Power: {type_info['power']})",
        "instance": crew_instances[instance_id],
    })


@app.route("/api/ec2/list")
def ec2_list():
    return jsonify({"instances": list(crew_instances.values())})


@app.route("/api/ec2/action", methods=["POST"])
def ec2_action():
    data = request.json
    instance_id = data.get("instance_id", "")
    action = data.get("action", "")
    if instance_id not in crew_instances:
        return jsonify({"error": "Crew member not found!"}), 404
    instance = crew_instances[instance_id]
    if action == "stop":
        instance["state"] = "stopped"
        msg = f"{instance['name']} is resting (stopped)"
    elif action == "start":
        instance["state"] = "running"
        msg = f"{instance['name']} is back in action (running)!"
    elif action == "terminate":
        name = instance["name"]
        del crew_instances[instance_id]
        msg = f"{name} has left the crew (terminated)!"
        log_event("EC2-Crew", "TerminateInstance", msg)
        return jsonify({"message": msg})
    else:
        return jsonify({"error": f"Unknown action: {action}"}), 400
    log_event("EC2-Crew", action.title(), msg)
    return jsonify({"message": msg, "instance": crew_instances.get(instance_id)})


# --- Lambda (Devil Fruit Powers) ---
DEVIL_FRUITS = {
    "gomu-gomu": {"name": "Gomu Gomu no Mi", "type": "Paramecia", "power": "Rubber body - stretches any input", "effect": "stretch"},
    "mera-mera": {"name": "Mera Mera no Mi", "type": "Logia", "power": "Fire - transforms input to uppercase (FIRE!)", "effect": "uppercase"},
    "hie-hie": {"name": "Hie Hie no Mi", "type": "Logia", "power": "Ice - freezes input (reverses string)", "effect": "reverse"},
    "ope-ope": {"name": "Ope Ope no Mi", "type": "Paramecia", "power": "Room - restructures input (sorts characters)", "effect": "sort"},
    "gura-gura": {"name": "Gura Gura no Mi", "type": "Paramecia", "power": "Quake - shakes up input (shuffles words)", "effect": "shake"},
    "pika-pika": {"name": "Pika Pika no Mi", "type": "Logia", "power": "Light - counts input at light speed", "effect": "count"},
    "nikyu-nikyu": {"name": "Nikyu Nikyu no Mi", "type": "Paramecia", "power": "Paw - repels and encodes input (base64)", "effect": "encode"},
    "hana-hana": {"name": "Hana Hana no Mi", "type": "Paramecia", "power": "Bloom - duplicates input", "effect": "duplicate"},
}


@app.route("/api/lambda/list-fruits")
def lambda_list_fruits():
    return jsonify({"devil_fruits": DEVIL_FRUITS})


@app.route("/api/lambda/invoke", methods=["POST"])
def lambda_invoke():
    data = request.json
    fruit = data.get("fruit_id", "")
    payload = data.get("payload", "")
    if fruit not in DEVIL_FRUITS:
        return jsonify({"error": "Devil Fruit not found!"}), 404
    df = DEVIL_FRUITS[fruit]
    start = time.time()
    # Simulate effects
    if df["effect"] == "stretch":
        result = " ~ ".join(list(payload))
    elif df["effect"] == "uppercase":
        result = payload.upper() + " 🔥"
    elif df["effect"] == "reverse":
        result = payload[::-1] + " ❄️"
    elif df["effect"] == "sort":
        result = "".join(sorted(payload))
    elif df["effect"] == "shake":
        words = payload.split()
        words.reverse()
        result = " ".join(words) + " 💥"
    elif df["effect"] == "count":
        result = f"Characters: {len(payload)}, Words: {len(payload.split())}, Sentences: {payload.count('.') + payload.count('!') + payload.count('?')} ⚡"
    elif df["effect"] == "encode":
        import base64
        result = base64.b64encode(payload.encode()).decode() + " 🐾"
    elif df["effect"] == "duplicate":
        result = (payload + " ") * 3 + "🌸"
    else:
        result = payload
    duration = round((time.time() - start) * 1000, 2)
    log_event("Lambda-DevilFruit", "Invoke", f"Used {df['name']}: {payload[:30]}...")
    return jsonify({
        "fruit": df["name"],
        "type": df["type"],
        "input": payload,
        "output": result,
        "duration_ms": duration,
        "billed_duration_ms": max(duration, 100),
    })


# --- DynamoDB (Poneglyph Database) ---
@app.route("/api/dynamodb/create-table", methods=["POST"])
def dynamodb_create_table():
    data = request.json
    name = data.get("table_name", "").strip()
    pk = data.get("partition_key", "id")
    if not name:
        return jsonify({"error": "Poneglyph collection needs a name!"}), 400
    if name in poneglyph_tables:
        return jsonify({"error": f"Poneglyph collection '{name}' already exists!"}), 409
    poneglyph_tables[name] = {"partition_key": pk, "items": {}, "created": datetime.now().isoformat()}
    log_event("DynamoDB-Poneglyph", "CreateTable", f"Created Poneglyph collection: {name}")
    return jsonify({"message": f"Poneglyph collection '{name}' carved! (Partition key: {pk})"})


@app.route("/api/dynamodb/put-item", methods=["POST"])
def dynamodb_put_item():
    data = request.json
    table = data.get("table_name", "")
    item = data.get("item", {})
    if table not in poneglyph_tables:
        return jsonify({"error": f"Poneglyph collection '{table}' not found!"}), 404
    pk = poneglyph_tables[table]["partition_key"]
    if pk not in item:
        return jsonify({"error": f"Item must have partition key '{pk}'!"}), 400
    key = item[pk]
    poneglyph_tables[table]["items"][key] = item
    log_event("DynamoDB-Poneglyph", "PutItem", f"Inscribed item '{key}' in '{table}'")
    return jsonify({"message": f"Inscription added to Poneglyph! Key: {key}"})


@app.route("/api/dynamodb/get-item")
def dynamodb_get_item():
    table = request.args.get("table_name", "")
    key = request.args.get("key", "")
    if table not in poneglyph_tables:
        return jsonify({"error": f"Poneglyph collection '{table}' not found!"}), 404
    if key not in poneglyph_tables[table]["items"]:
        return jsonify({"error": f"Inscription '{key}' not found!"}), 404
    return jsonify({"item": poneglyph_tables[table]["items"][key]})


@app.route("/api/dynamodb/scan")
def dynamodb_scan():
    table = request.args.get("table_name", "")
    if table not in poneglyph_tables:
        return jsonify({"error": f"Poneglyph collection '{table}' not found!"}), 404
    return jsonify({
        "items": list(poneglyph_tables[table]["items"].values()),
        "count": len(poneglyph_tables[table]["items"]),
    })


@app.route("/api/dynamodb/list-tables")
def dynamodb_list_tables():
    tables = [
        {"name": k, "partition_key": v["partition_key"], "item_count": len(v["items"]), "created": v["created"]}
        for k, v in poneglyph_tables.items()
    ]
    return jsonify({"tables": tables})


# --- SQS (Den Den Mushi Queue) ---
@app.route("/api/sqs/create-queue", methods=["POST"])
def sqs_create_queue():
    data = request.json
    name = data.get("queue_name", "").strip()
    if not name:
        return jsonify({"error": "Den Den Mushi queue needs a name!"}), 400
    if name in den_den_mushi_queues:
        return jsonify({"error": f"Queue '{name}' already exists!"}), 409
    den_den_mushi_queues[name] = {"messages": [], "created": datetime.now().isoformat()}
    log_event("SQS-DenDenMushi", "CreateQueue", f"Created queue: {name}")
    return jsonify({"message": f"Den Den Mushi queue '{name}' ready! Purupurupuru~ 🐌"})


@app.route("/api/sqs/send-message", methods=["POST"])
def sqs_send_message():
    data = request.json
    queue = data.get("queue_name", "")
    body = data.get("message_body", "")
    if queue not in den_den_mushi_queues:
        return jsonify({"error": f"Queue '{queue}' not found!"}), 404
    msg_id = str(uuid.uuid4())[:8]
    den_den_mushi_queues[queue]["messages"].append({
        "id": msg_id,
        "body": body,
        "sent": datetime.now().isoformat(),
        "visible": True,
    })
    log_event("SQS-DenDenMushi", "SendMessage", f"Message sent to '{queue}': {body[:50]}")
    return jsonify({"message": f"Message transmitted! Gacha! 🐌 (ID: {msg_id})"})


@app.route("/api/sqs/receive-message", methods=["POST"])
def sqs_receive_message():
    data = request.json
    queue = data.get("queue_name", "")
    if queue not in den_den_mushi_queues:
        return jsonify({"error": f"Queue '{queue}' not found!"}), 404
    messages = den_den_mushi_queues[queue]["messages"]
    visible = [m for m in messages if m["visible"]]
    if not visible:
        return jsonify({"message": "No messages in the Den Den Mushi queue!", "messages": []})
    msg = visible[0]
    msg["visible"] = False
    return jsonify({"message": "Message received! Purupurupuru~ Gacha!", "received": msg})


@app.route("/api/sqs/delete-message", methods=["DELETE"])
def sqs_delete_message():
    data = request.json
    queue = data.get("queue_name", "")
    msg_id = data.get("message_id", "")
    if queue not in den_den_mushi_queues:
        return jsonify({"error": f"Queue '{queue}' not found!"}), 404
    messages = den_den_mushi_queues[queue]["messages"]
    den_den_mushi_queues[queue]["messages"] = [m for m in messages if m["id"] != msg_id]
    return jsonify({"message": f"Message {msg_id} deleted from queue!"})


@app.route("/api/sqs/list-queues")
def sqs_list_queues():
    queues = [
        {"name": k, "message_count": len([m for m in v["messages"] if m["visible"]]), "created": v["created"]}
        for k, v in den_den_mushi_queues.items()
    ]
    return jsonify({"queues": queues})


# --- IAM (Crew Roles) ---
@app.route("/api/iam/list-roles")
def iam_list_roles():
    return jsonify({"roles": crew_roles})


# --- CloudWatch (Observation Haki) ---
@app.route("/api/cloudwatch/logs")
def cloudwatch_logs():
    limit = request.args.get("limit", 50, type=int)
    service_filter = request.args.get("service", "")
    logs = observation_haki_logs[-limit:]
    if service_filter:
        logs = [l for l in logs if service_filter.lower() in l["service"].lower()]
    return jsonify({"logs": list(reversed(logs)), "total": len(observation_haki_logs)})


@app.route("/api/cloudwatch/metrics")
def cloudwatch_metrics():
    return jsonify({
        "metrics": {
            "treasure_vaults": len(treasure_vaults),
            "total_treasures": sum(len(v["objects"]) for v in treasure_vaults.values()),
            "active_crew": len([i for i in crew_instances.values() if i["state"] == "running"]),
            "stopped_crew": len([i for i in crew_instances.values() if i["state"] == "stopped"]),
            "poneglyph_tables": len(poneglyph_tables),
            "total_inscriptions": sum(len(t["items"]) for t in poneglyph_tables.values()),
            "den_den_mushi_queues": len(den_den_mushi_queues),
            "pending_messages": sum(len([m for m in q["messages"] if m["visible"]]) for q in den_den_mushi_queues.values()),
            "total_events": len(observation_haki_logs),
        }
    })


# --- Architecture Map ---
@app.route("/api/architecture")
def architecture():
    return jsonify({
        "world": "Grand Line Cloud",
        "regions": [
            {"name": "East Blue (us-east-1)", "description": "Where it all begins. Most popular region.", "islands": ["Shell Town", "Orange Town", "Syrup Village", "Baratie", "Arlong Park"]},
            {"name": "West Blue (us-west-2)", "description": "Home of many famous pirates.", "islands": ["Ohara", "Ilusia Kingdom"]},
            {"name": "North Blue (eu-west-1)", "description": "Cold and strategic.", "islands": ["Lvneel Kingdom", "Flevance", "Spider Miles"]},
            {"name": "South Blue (ap-southeast-1)", "description": "Warm and diverse.", "islands": ["Briss Kingdom", "Torino Kingdom"]},
            {"name": "Grand Line (ap-northeast-1)", "description": "The premium region. Higher performance, higher cost.", "islands": ["Alabasta", "Skypiea", "Water 7", "Thriller Bark", "Sabaody"]},
            {"name": "New World (eu-central-1)", "description": "Enterprise-grade region. For serious workloads only.", "islands": ["Punk Hazard", "Dressrosa", "Whole Cake Island", "Wano", "Egghead"]},
        ]
    })


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("  ⚓ GRAND LINE CLOUD - Learn AWS Through One Piece! ⚓")
    print("=" * 60)
    print("  Setting sail from http://127.0.0.1:5000")
    print("  The King of Cloud awaits!\n")
    app.run(debug=True, port=5000)
