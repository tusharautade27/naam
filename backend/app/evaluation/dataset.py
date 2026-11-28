
"""
Synthetic evaluation dataset for multilingual name matching.

Important:
The labels in this dataset are synthetic assumed labels created
for initial algorithm evaluation. They are not verified identity
ground-truth labels.

A spelling or transliteration similarity does not prove that two
names belong to the same person. Similarly, different-looking names
do not establish that they belong to different people.

The dataset is intended for preliminary benchmarking of the
matching algorithm and should not be used to make real identity,
fraud, or compliance decisions.

Labels:
- match: Assumed positive match for evaluation purposes.
- non_match: Assumed negative match for evaluation purposes.
"""

EVALUATION_DATASET = []

def add_pairs(pairs, label, category):
    for name1, name2 in pairs:
        EVALUATION_DATASET.append({
            "name1": name1,
            "name2": name2,
            "label": label,
            "category": category,
        })


# 1. Latin names - 30 examples
add_pairs([
    ("Rohan", "rohan"),
    ("Tushar", "TUSHAR"),
    ("Amit", "Amit"),
    ("Rahul", "rahul"),
    ("Priya", "PRIYA"),
    ("Sneha", "sneha"),
    ("Arjun", "ARJUN"),
    ("Neha", "neha"),
    ("Vikas", "VIKAS"),
    ("Anjali", "anjali"),
    ("Sanjay", "SANJAY"),
    ("Pooja", "pooja"),
    ("Kiran", "KIRAN"),
    ("Manish", "manish"),
    ("Kavita", "KAVITA"),
    ("Deepak", "deepak"),
    ("Meena", "MEENA"),
    ("Nikhil", "nikhil"),
    ("Swati", "SWATI"),
    ("Akash", "akash"),
    ("Mohamed Ali", "mohamed ali"),
    ("Rajesh Kumar", "RAJESH KUMAR"),
    ("Aarav Sharma", "aarav sharma"),
    ("Simran Kaur", "SIMRAN KAUR"),
    ("Vijay Patil", "vijay patil"),
    ("Aditya Joshi", "ADITYA JOSHI"),
    ("Riya Shah", "riya shah"),
    ("Suresh More", "SURESH MORE"),
    ("Nitin Pawar", "nitin pawar"),
    ("Asha Deshmukh", "ASHA DESHMUKH"),
], "match", "latin")


# 2. Devanagari names - 30 examples
add_pairs([
    ("रोहन", "रोहन"),
    ("तुषार", "तुषार"),
    ("अमित", "अमित"),
    ("राहुल", "राहुल"),
    ("प्रिया", "प्रिया"),
    ("स्नेहा", "स्नेहा"),
    ("अर्जुन", "अर्जुन"),
    ("नेहा", "नेहा"),
    ("विकास", "विकास"),
    ("अंजली", "अंजली"),
    ("संजय", "संजय"),
    ("पूजा", "पूजा"),
    ("किरण", "किरण"),
    ("मनीष", "मनीष"),
    ("कविता", "कविता"),
    ("दीपक", "दीपक"),
    ("मीना", "मीना"),
    ("निखिल", "निखिल"),
    ("स्वाती", "स्वाती"),
    ("आकाश", "आकाश"),
    ("मोहम्मद अली", "मोहम्मद अली"),
    ("राजेश कुमार", "राजेश कुमार"),
    ("आरव शर्मा", "आरव शर्मा"),
    ("सिमरन कौर", "सिमरन कौर"),
    ("विजय पाटील", "विजय पाटील"),
    ("आदित्य जोशी", "आदित्य जोशी"),
    ("रिया शाह", "रिया शाह"),
    ("सुरेश मोरे", "सुरेश मोरे"),
    ("नितीन पवार", "नितीन पवार"),
    ("आशा देशमुख", "आशा देशमुख"),
], "match", "devanagari")


# 3. Cross-script names - 30 examples
add_pairs([
    ("Rohan", "रोहन"),
    ("Tushar", "तुषार"),
    ("Amit", "अमित"),
    ("Rahul", "राहुल"),
    ("Priya", "प्रिया"),
    ("Sneha", "स्नेहा"),
    ("Arjun", "अर्जुन"),
    ("Neha", "नेहा"),
    ("Vikas", "विकास"),
    ("Anjali", "अंजली"),
    ("Sanjay", "संजय"),
    ("Pooja", "पूजा"),
    ("Kiran", "किरण"),
    ("Manish", "मनीष"),
    ("Kavita", "कविता"),
    ("Deepak", "दीपक"),
    ("Meena", "मीना"),
    ("Nikhil", "निखिल"),
    ("Swati", "स्वाती"),
    ("Akash", "आकाश"),
    ("Mohamed Ali", "मोहम्मद अली"),
    ("Rajesh Kumar", "राजेश कुमार"),
    ("Aarav Sharma", "आरव शर्मा"),
    ("Simran Kaur", "सिमरन कौर"),
    ("Vijay Patil", "विजय पाटील"),
    ("Aditya Joshi", "आदित्य जोशी"),
    ("Riya Shah", "रिया शाह"),
    ("Suresh More", "सुरेश मोरे"),
    ("Nitin Pawar", "नितीन पवार"),
    ("Asha Deshmukh", "आशा देशमुख"),
], "match", "cross_script")


# 4. Spelling variations - 20 examples
add_pairs([
    ("Mohamed Ali", "Mohamed Aly"),
    ("Rahul", "Rahulh"),
    ("Amit", "Amitt"),
    ("Sanjay", "Sanjai"),
    ("Kiran", "Kiraan"),
    ("Rohan", "Rohan "),
    ("Vijay", "Vijayh"),
    ("Suresh", "Sures"),
    ("Pooja", "Puja"),
    ("Neha", "Neeha"),
    ("Aakash", "Akash"),
    ("Nikhil", "Nikhill"),
    ("Prakash", "Praksh"),
    ("Anjali", "Anjalee"),
    ("Manish", "Maneesh"),
    ("Deepak", "Dipak"),
    ("Meena", "Mina"),
    ("Kavita", "Kavitha"),
    ("Aditya", "Aditeya"),
    ("Swati", "Swathi"),
], "match", "spelling_variation")


# 5. Different names - 40 examples
add_pairs([
    ("Rohan", "Alexander"),
    ("Tushar", "Priya"),
    ("Amit", "Sneha"),
    ("Rahul", "Anjali"),
    ("Vikas", "Neha"),
    ("Arjun", "Kavita"),
    ("Sanjay", "Meena"),
    ("Deepak", "Swati"),
    ("Nikhil", "Pooja"),
    ("Manish", "Simran"),
    ("Rohan", "Tushar"),
    ("Priya", "Vikas"),
    ("Amit", "Kiran"),
    ("Sneha", "Rahul"),
    ("Neha", "Deepak"),
    ("Anjali", "Nikhil"),
    ("Kavita", "Sanjay"),
    ("Meena", "Arjun"),
    ("Swati", "Manish"),
    ("Pooja", "Akash"),
    ("रोहन", "अमित"),
    ("तुषार", "प्रिया"),
    ("राहुल", "स्नेहा"),
    ("अर्जुन", "विकास"),
    ("नेहा", "अंजली"),
    ("किरण", "दीपक"),
    ("मनीष", "पूजा"),
    ("संजय", "कविता"),
    ("निखिल", "मीना"),
    ("आकाश", "स्वाती"),
    ("Rohan", "अमित"),
    ("Tushar", "प्रिया"),
    ("Rahul", "स्नेहा"),
    ("Amit", "विकास"),
    ("Priya", "नेहा"),
    ("Deepak", "अर्जुन"),
    ("Sanjay", "किरण"),
    ("Vikas", "मनीष"),
    ("Neha", "पूजा"),
    ("Anjali", "निखिल"),
], "non_match", "different_names")


assert len(EVALUATION_DATASET) == 150


# ---------------------------------------------------------------------------
# Supplementary synthetic dataset (name order, punctuation, multi-part
# cross-script, mixed script). Same caveat as above: labels are synthetic
# assumed labels, not verified identity ground truth. It is kept separate so
# the original 150-pair benchmark stays unchanged.
# ---------------------------------------------------------------------------

SUPPLEMENTARY_DATASET = []


def _add_supplementary(pairs, label, category):
    for name1, name2 in pairs:
        SUPPLEMENTARY_DATASET.append({
            "name1": name1,
            "name2": name2,
            "label": label,
            "category": category,
        })


_add_supplementary([
    ("Rahul Sharma", "Sharma Rahul"),
    ("Priya Singh", "Singh Priya"),
    ("Amit Kumar", "Kumar Amit"),
    ("राहुल शर्मा", "शर्मा राहुल"),
    ("Rahul Sharma", "शर्मा राहुल"),
    ("राहुल शर्मा", "Sharma Rahul"),
], "match", "name_order")

_add_supplementary([
    ("O'Brien", "OBrien"),
    ("Sharma, Rahul", "Rahul Sharma"),
    ("Rahul  Sharma", "rahul-sharma"),
    ("R. Sharma", "R Sharma"),
    ("Mary-Ann Joseph", "Mary Ann Joseph"),
    ("Ｒａｈｕｌ", "Rahul"),
], "match", "punctuation")

_add_supplementary([
    ("Rahul Sharma", "राहुल शर्मा"),
    ("Rajesh Kumar", "राजेश कुमार"),
    ("Priya Singh", "प्रिया सिंह"),
    ("Amit Kumar", "अमित कुमार"),
    ("राहुल शर्मा", "Rahul Sharma"),
    ("अमित कुमार", "Amit Kumar"),
], "match", "cross_script_multipart")

_add_supplementary([
    ("Rahul Sharma", "Amit Kumar"),
    ("Rahul Sharma", "अमित कुमार"),
    ("राहुल शर्मा", "Priya Singh"),
    ("Sharma, Priya", "Rahul Kumar"),
    ("Neha Verma", "Deepak Joshi"),
    ("नेहा वर्मा", "Deepak Joshi"),
], "non_match", "multipart_different")

_add_supplementary([
    ("Tushar तुषार", "Tushar"),
    ("Rahul राहुल", "राहुल"),
], "match", "mixed_script")
