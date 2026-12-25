import json

class UserData:

    def __init__(self, json_str: str):
        self.root = json.loads(json_str)
        self.status_code = self.root["code"]
        self.__parse_data()
        self.__parse_subjects()

    def __parse_data(self):
        self.data = self.root["data"]
        self.name = self.data["nama"]
        self.transcript = self.data["transkrip"]

        self.credits = 0
        for subject in self.transcript:
            self.credits += subject["sks"]

    def __parse_subjects(self):
        self.subjects: dict[str, dict] = {}
        for subject in self.transcript:
            subject_code = subject["kode_mk"].strip()
            subject_name = subject["nama"].strip()
            subject_grade = subject["nilai_huruf"]
            subject_credit = int(subject["sks"])
            subject_grade_point = self.__to_point(subject["nilai_huruf"])
            subject_semester = subject["smt_mk"]
            subject_smt_id = subject["id_smt"]
            self.subjects[subject_code] = {
                "name": subject_name,
                "grade": subject_grade,
                "semester": subject_semester,
                "smt_id": subject_smt_id,
                "grade_point": subject_grade_point,
                "credit": subject_credit
            }

    def __to_point(self, grade: str):
        match grade:
            case "A":
                return 4.0
            case "AB":
                return 3.5
            case "B":
                return 3.0
            case "BC":
                return 2.5
            case "C":
                return 2.0
            case "D":
                return 1.0
            case "E":
                return 0.0
        return -1.0

    def is_valid(self):
        return self.status_code == 200

    def get_name(self):
        return self.name

    def get_credits(self):
        return self.credits

    def get_gpa(self):
        credits_acumulation = 0.0
        for subject in self.subjects.values():
            if subject["grade_point"] != -1.0:
                credits_acumulation += subject["credit"] * subject["grade_point"]
        return round(credits_acumulation / self.credits, 2)

    def get_gps(self, semester):
        semester_credits = 0.0
        semester_credits_acumulation = 0.0
        for subject in self.subjects.values():
            if(subject["semester"] == str(semester)):
                if subject["grade_point"] != -1.0:
                    semester_credits_acumulation += subject["credit"] * subject["grade_point"]
                semester_credits += subject["credit"]
        return round(semester_credits_acumulation / semester_credits, 2)

    def get_subjects(self):
        return self.subjects

    def get_subjects_smt(self, semester):
        subjects: dict[str, dict] = {}
        for subject in self.subjects:
            if self.subjects[subject].get("semester") == str(semester):
                subjects[subject] = self.subjects[subject]
        return subjects
