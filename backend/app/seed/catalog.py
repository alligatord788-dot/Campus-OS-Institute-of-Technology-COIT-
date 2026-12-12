"""Static catalogue for the synthetic institute. All people and companies are fictional."""
from __future__ import annotations

INSTITUTE = "Campus OS Institute of Technology"

DEPARTMENTS = [
    ("CHE", "Chemical Engineering", "CH"),
    ("CSE", "Computer Science & Engineering", "CO"),
    ("EE", "Electrical Engineering", "EL"),
    ("ME", "Mechanical Engineering", "MC"),
]

# (title, skills, topics, is_lab) for semester levels 1..7, three courses each.
COURSES: dict[str, list[list[tuple[str, list[str], list[str], bool]]]] = {
    "CHE": [
        [("Calculus and Linear Algebra", ["Mathematics"], ["Limits", "Matrices", "Eigenvalues"], False),
         ("Physical and Organic Chemistry", ["Chemistry"], ["Kinetics", "Equilibria", "Reaction mechanisms"], False),
         ("Programming in Python", ["Python"], ["Control flow", "Functions", "NumPy basics"], False)],
        [("Differential Equations", ["Mathematics"], ["ODEs", "Laplace transforms", "PDE basics"], False),
         ("Material and Energy Balances", ["Process calculations"], ["Recycle streams", "Combustion", "Energy balance"], False),
         ("Engineering Drawing", ["CAD"], ["Projections", "Sections", "P&ID symbols"], False)],
        [("Fluid Mechanics", ["Fluid mechanics"], ["Bernoulli equation", "Pipe flow", "Pumps"], False),
         ("Chemical Engineering Thermodynamics", ["Thermodynamics"], ["Phase equilibria", "Fugacity", "Cycles"], False),
         ("Numerical Methods with Python", ["Python", "Numerical methods"], ["Root finding", "ODE solvers", "Regression"], False)],
        [("Mass Transfer I", ["Mass transfer"], ["Diffusion", "Absorption", "Distillation basics"], False),
         ("Mechanical Operations", ["Particle technology"], ["Size reduction", "Filtration", "Fluidisation"], False),
         ("Chemical Engineering Lab I", ["Lab techniques", "Technical writing"], ["Flow measurement", "Viscometry"], True)],
        [("Heat Transfer", ["Heat transfer"], ["Conduction", "Convection", "Heat exchangers", "Radiation"], False),
         ("Chemical Reaction Engineering", ["Reaction engineering", "Reaction kinetics"], ["Rate laws", "CSTR and PFR design", "Non-ideal reactors"], False),
         ("Process Data Analytics", ["Python", "Data analysis", "Statistics"], ["Regression", "Process monitoring", "Control charts"], False)],
        [("Mass Transfer II", ["Mass transfer"], ["Distillation", "Extraction", "Drying"], False),
         ("Process Equipment Design", ["Process design"], ["Pressure vessels", "Heat exchanger design"], False),
         ("Transport Phenomena", ["Transport phenomena", "CFD"], ["Momentum transport", "Boundary layers"], False)],
        [("Process Control Lab", ["Process control", "Lab techniques"], ["PID tuning", "Level control", "Cascade control"], True),
         ("Process Safety and Hazard Analysis", ["Process safety", "HAZOP"], ["HAZOP", "Relief systems", "Risk assessment"], False),
         ("Plant Design and Economics", ["Process design", "Cost estimation"], ["Capital cost", "Profitability", "Flowsheeting"], False)],
    ],
    "CSE": [
        [("Calculus and Linear Algebra", ["Mathematics"], ["Limits", "Matrices"], False),
         ("Introduction to Programming", ["C programming", "Programming"], ["Pointers", "Arrays", "Recursion"], False),
         ("Digital Logic", ["Digital electronics"], ["Boolean algebra", "Sequential circuits"], False)],
        [("Discrete Mathematics", ["Mathematics"], ["Logic", "Graphs", "Counting"], False),
         ("Data Structures", ["Data structures"], ["Trees", "Heaps", "Hashing"], False),
         ("Programming Lab", ["Programming", "Git"], ["Debugging", "Testing"], True)],
        [("Algorithms", ["Algorithms", "Data structures"], ["Greedy", "Dynamic programming", "Graphs"], False),
         ("Computer Organisation", ["Computer architecture"], ["Pipelining", "Caches"], False),
         ("Object-Oriented Programming", ["Java", "OOP"], ["Classes", "Interfaces", "Design patterns"], False)],
        [("Operating Systems", ["Operating systems", "Linux"], ["Processes", "Scheduling", "Memory"], False),
         ("Database Systems", ["SQL", "DBMS"], ["Normalisation", "Transactions", "Indexing"], False),
         ("Software Engineering Lab", ["Git", "Testing", "REST APIs"], ["Agile", "CI basics"], True)],
        [("Computer Networks", ["Computer networks"], ["TCP/IP", "Routing", "HTTP"], False),
         ("Machine Learning", ["Machine learning", "Python", "Statistics"], ["Regression", "Classification", "Validation"], False),
         ("Theory of Computation", ["Theory of computation"], ["Automata", "Turing machines"], False)],
        [("Compiler Design", ["Compilers"], ["Parsing", "Code generation"], False),
         ("Distributed Systems", ["Distributed systems", "Cloud computing"], ["Consensus", "Replication"], False),
         ("Web Development Lab", ["JavaScript", "React", "REST APIs"], ["Frontend", "APIs"], True)],
        [("Deep Learning", ["Deep learning", "Python"], ["CNNs", "Transformers"], False),
         ("Cloud Computing", ["Cloud computing", "Docker"], ["Containers", "Serverless"], False),
         ("Information Security", ["Security"], ["Cryptography", "Web security"], False)],
    ],
    "EE": [
        [("Calculus and Linear Algebra", ["Mathematics"], ["Limits", "Matrices"], False),
         ("Basic Electrical Engineering", ["Circuits"], ["KVL and KCL", "AC circuits"], False),
         ("Programming in Python", ["Python"], ["Functions", "Plotting"], False)],
        [("Circuit Theory", ["Circuits"], ["Network theorems", "Transients"], False),
         ("Electronic Devices", ["Electronics"], ["Diodes", "Transistors"], False),
         ("Electrical Workshop", ["Lab techniques"], ["Wiring", "Measurements"], True)],
        [("Signals and Systems", ["Signals and systems", "MATLAB"], ["Fourier", "Laplace"], False),
         ("Analog Electronics", ["Analog electronics"], ["Amplifiers", "Op-amps"], False),
         ("Electromagnetic Fields", ["Electromagnetics"], ["Maxwell equations"], False)],
        [("Digital Electronics", ["Digital electronics", "Verilog"], ["Combinational logic", "FSMs"], False),
         ("Electrical Machines", ["Electrical machines"], ["Transformers", "Induction motors"], False),
         ("Electronics Lab", ["Lab techniques", "PCB design"], ["Amplifier design"], True)],
        [("Control Systems", ["Control systems", "MATLAB"], ["Root locus", "Bode plots", "PID"], False),
         ("Power Systems", ["Power systems"], ["Load flow", "Faults"], False),
         ("Microprocessors and Embedded Systems", ["Embedded C", "Microcontrollers"], ["ARM basics", "Interrupts"], False)],
        [("Power Electronics", ["Power electronics"], ["Converters", "Inverters"], False),
         ("Communication Systems", ["Communication systems"], ["Modulation", "Noise"], False),
         ("Embedded Systems Lab", ["Embedded C", "Microcontrollers", "PCB design"], ["Sensors", "UART/SPI/I2C"], True)],
        [("VLSI Design", ["VLSI", "Verilog", "Digital electronics"], ["CMOS", "Timing"], False),
         ("Renewable Energy Systems", ["Power systems", "Renewable energy"], ["Solar PV", "Wind"], False),
         ("Machine Learning for Signals", ["Machine learning", "Python"], ["Feature extraction", "Classification"], False)],
    ],
    "ME": [
        [("Calculus and Linear Algebra", ["Mathematics"], ["Limits", "Matrices"], False),
         ("Engineering Mechanics", ["Engineering mechanics"], ["Statics", "Dynamics"], False),
         ("Programming in Python", ["Python"], ["Functions", "Plotting"], False)],
        [("Strength of Materials", ["Engineering mechanics"], ["Stress", "Bending", "Torsion"], False),
         ("Engineering Graphics and CAD", ["CAD", "SolidWorks"], ["Projections", "3D modelling"], False),
         ("Workshop Practice", ["Manufacturing"], ["Machining", "Welding"], True)],
        [("Thermodynamics", ["Thermodynamics"], ["Laws of thermodynamics", "Cycles"], False),
         ("Kinematics of Machines", ["Mechanisms"], ["Linkages", "Cams", "Gears"], False),
         ("Manufacturing Processes", ["Manufacturing"], ["Casting", "Forming", "Machining"], False)],
        [("Fluid Mechanics", ["Fluid mechanics"], ["Pipe flow", "Boundary layers"], False),
         ("Machine Design", ["Machine design", "GD&T"], ["Shafts", "Bearings", "Fatigue"], False),
         ("Mechanical Lab I", ["Lab techniques"], ["Material testing"], True)],
        [("Heat and Mass Transfer", ["Heat transfer"], ["Conduction", "Convection", "Fins"], False),
         ("Dynamics of Machines", ["Vibrations"], ["Balancing", "Vibrations"], False),
         ("Finite Element Methods", ["Finite element methods", "ANSYS"], ["Meshing", "Stiffness matrix"], False)],
        [("IC Engines", ["IC engines"], ["Combustion", "Emissions"], False),
         ("Metrology and Quality", ["Metrology", "GD&T"], ["Tolerances", "Quality control"], False),
         ("CAD/CAM Lab", ["CAD", "CNC programming"], ["CNC", "Toolpaths"], True)],
        [("Robotics", ["Robotics", "Python"], ["Kinematics", "Control"], False),
         ("Industrial Engineering", ["Operations research", "Excel"], ["Scheduling", "Inventory"], False),
         ("Computational Fluid Dynamics", ["CFD", "ANSYS Fluent", "Fluid mechanics"], ["Discretisation", "Turbulence models"], False)],
    ],
}

FACULTY = {
    "CHE": [("Ananya Rao", "Associate Professor", "Catalysis and Reaction Engineering Lab"),
            ("Vikram Menon", "Professor", "Process Systems Lab"),
            ("Sana Qureshi", "Assistant Professor", "Transport Phenomena Lab")],
    "CSE": [("Rahul Iyer", "Professor", "Systems Lab"),
            ("Meera Krishnan", "Associate Professor", "Learning Analytics Lab"),
            ("Arjun Bhatt", "Assistant Professor", "Web Systems Lab")],
    "EE": [("Kavita Deshpande", "Professor", "Power Systems Lab"),
           ("Nikhil Joshi", "Associate Professor", "Embedded Systems Lab"),
           ("Farah Siddiqui", "Assistant Professor", "VLSI Lab")],
    "ME": [("Suresh Nair", "Professor", "Thermal Sciences Lab"),
           ("Priya Kulkarni", "Associate Professor", "Design and Manufacturing Lab"),
           ("Harpreet Gill", "Assistant Professor", "Robotics Lab")],
}

ADMINS = [("Kiran Bose", "Registrar"), ("Neha Arora", "Placement Officer")]

FIRST = ["Aarav", "Vivaan", "Aditya", "Ishaan", "Kabir", "Reyansh", "Arjun", "Sai", "Dhruv", "Krish",
         "Ananya", "Diya", "Saanvi", "Myra", "Aadhya", "Kiara", "Isha", "Meera", "Tara", "Nisha",
         "Rohan", "Kunal", "Nikhil", "Pranav", "Yash", "Aryan", "Siddharth", "Manav", "Harsh", "Varun",
         "Pooja", "Sneha", "Kavya", "Riya", "Shreya", "Aditi", "Neha", "Tanvi", "Lakshmi", "Fatima",
         "Zoya", "Imran", "Rahul", "Gaurav", "Simran", "Jaspreet", "Anjali", "Divya", "Tejas", "Om"]
LAST = ["Sharma", "Verma", "Gupta", "Iyer", "Nair", "Reddy", "Patel", "Shah", "Das", "Bose",
        "Mukherjee", "Kulkarni", "Joshi", "Menon", "Pillai", "Khan", "Singh", "Kaur", "Chauhan", "Yadav",
        "Mishra", "Pandey", "Agarwal", "Rao", "Naidu", "Hegde", "Sethi", "Malhotra", "Ghosh", "Bhat"]

INTERESTS = {
    "CHE": ["Process design", "Sustainability", "Research", "Data analytics", "Energy"],
    "CSE": ["Software development", "AI/ML", "Data analytics", "Cybersecurity", "Research"],
    "EE": ["Embedded systems", "Power and energy", "VLSI", "AI/ML", "Research"],
    "ME": ["Design", "Automotive", "Robotics", "Manufacturing", "Research"],
}
EXTRA_SKILLS = {
    "CHE": ["Excel", "Aspen Plus", "MATLAB", "Communication", "Technical writing"],
    "CSE": ["Git", "SQL", "React", "Docker", "Communication"],
    "EE": ["MATLAB", "Arduino", "PCB design", "Python", "Communication"],
    "ME": ["SolidWorks", "AutoCAD", "MATLAB", "Excel", "Communication"],
}
GOALS = {
    "CHE": ["Process Engineer", "Data Analyst", "Higher studies (M.Tech/PhD)", "Process Safety Engineer"],
    "CSE": ["Software Engineer", "Data Scientist", "ML Engineer", "Security Analyst"],
    "EE": ["Embedded Engineer", "VLSI Design Engineer", "Power Systems Engineer", "Data Analyst"],
    "ME": ["Design Engineer", "CFD Analyst", "Robotics Engineer", "Manufacturing Engineer"],
}

FEEDBACK_COMMENTS = {
    "positive": [
        "Examples from real plants made the concepts click.",
        "The tutorials were very well structured and the professor is approachable.",
        "Loved the problem-solving sessions, clear explanations every week.",
        "Assignments were challenging but fair and matched the lectures.",
        "Office hours helped a lot before the mid-sem.",
    ],
    "negative": [
        "The pace in the second half was too fast to follow.",
        "Too much derivation on the board and very few solved numericals.",
        "Slides are dense and hard to revise from before exams.",
        "Lab instructions were unclear and the equipment was often not ready.",
        "Hard to keep up with the heat exchanger design part, needs more worked examples.",
    ],
    "mixed": [
        "Good content but the mid-sem was much harder than the quizzes.",
        "Concepts are clear in class, but I struggle with the numericals at home.",
        "Interesting course, though more practice problems before tests would help.",
        "Helpful professor, but the course needs more time on radiation and convection.",
    ],
}

# Fictional companies only; every name carries "(demo)" in the UI.
CORPORATE = [
    ("Saptarishi Analytics (demo)", "Data Analyst Intern", "corporate_internship", ["SQL", "Python", "Excel", "Data visualization"], [], [2024, 2025], 6.5, "₹25,000/month", "Bengaluru", "hybrid", True),
    ("Narmada Process Systems (demo)", "Graduate Engineer Trainee — Process", "corporate_job", ["Process simulation", "Heat transfer", "Mass transfer", "Aspen Plus"], ["CHE"], [2023], 6.5, "₹9.5 LPA", "Vadodara", "onsite", True),
    ("Narmada Process Systems (demo)", "Summer Intern — Process Safety", "corporate_internship", ["Process safety", "HAZOP", "Excel"], ["CHE"], [2024], 6.0, "₹20,000/month", "Vadodara", "onsite", True),
    ("Kaveri Cloudworks (demo)", "SDE Intern", "corporate_internship", ["Data structures", "Algorithms", "Python", "Git"], ["CSE", "EE"], [2024], 7.0, "₹60,000/month", "Hyderabad", "hybrid", True),
    ("Kaveri Cloudworks (demo)", "Software Engineer (New Grad)", "corporate_job", ["Data structures", "Algorithms", "SQL", "REST APIs"], ["CSE", "EE"], [2023], 7.0, "₹18 LPA", "Hyderabad", "onsite", True),
    ("Ganga Power Grid Solutions (demo)", "Graduate Engineer Trainee — Electrical", "corporate_job", ["Power systems", "Control systems", "MATLAB"], ["EE"], [2023], 6.5, "₹8 LPA", "Noida", "onsite", True),
    ("Ashoka Motors R&D (demo)", "Design Engineer Intern", "corporate_internship", ["CAD", "Finite element methods", "SolidWorks"], ["ME"], [2024], 6.5, "₹18,000/month", "Pune", "onsite", True),
    ("Ashoka Motors R&D (demo)", "CFD Analyst", "corporate_job", ["CFD", "Fluid mechanics", "Python", "ANSYS Fluent"], ["ME", "CHE"], [2023], 7.0, "₹10 LPA", "Pune", "onsite", True),
    ("Lakshya Fintech (demo)", "Business Analyst Intern", "corporate_internship", ["Excel", "SQL", "Communication", "Statistics"], [], [2024, 2025], 6.0, "₹30,000/month", "Mumbai", "remote", True),
    ("Indus Semiconductor Labs (demo)", "VLSI Verification Intern", "corporate_internship", ["Verilog", "Digital electronics", "Python"], ["EE", "CSE"], [2024], 7.0, "₹40,000/month", "Bengaluru", "onsite", False),
]
