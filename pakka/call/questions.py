"""What the agent asks. Wording is fixed per language; learned questions are appended."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Question:
    field: str
    kind: str  # money | yesno | days | text
    hi: str
    en: str


CORE = (
    Question("in_hand", "money", "Haath mein mahine ka kitna aayega, saari katauti ke baad?",
             "How much comes in hand each month, after every cut?"),
    Question("cuts", "text", "Kya kya katega: room, khana, uniform, PF, advance?",
             "What gets cut: room, food, uniform, PF, advance?"),
    Question("pre_wage_payment", "yesno", "Kya worker ko pehli tankhwah se pehle kuch bhi dena hoga?",
             "Does the worker have to pay anything before the first salary?"),
    Question("pay_day", "text", "Tankhwah kis tareekh ko aur kaise milti hai?", "Which date is pay, and how?"),
    Question("hours", "text", "Roz kitne ghante, aur hafte ki chhutti kab?", "Hours per day and the weekly off?"),
    Question("festival_leave_days", "days", "Tyohar par ghar jaane ke liye kitne din chhutti milegi?",
             "How many days of leave to go home for the festival?"),
    Question("position_open", "yesno", "Kya yeh jagah abhi khaali hai?", "Is the position open now?"),
)

APPOINTMENT = Question("appointment_letter", "yesno", "Appointment letter denge?", "Will you give an appointment letter?")
YEARLY_FARE = Question("yearly_fare", "yesno", "Saal mein ek baar ghar ka kiraya denge?",
                       "Will you pay the fare home once a year?")
ROOM = Question("room_charge", "charge", "Room, bijli aur paani ka mahine ka kitna lagega?",
                "What is the monthly charge for room, light and water?")


def plan(trade, bank, covered=False, interstate=False, room_offered=False, festivals_in_window=True):
    """The call, in order. bank is a causes.QuestionBank."""
    questions = [q for q in CORE if festivals_in_window or q.field != "festival_leave_days"]
    if room_offered:
        questions.append(ROOM)
    if covered:
        questions.append(APPOINTMENT)
    if interstate:
        questions.append(YEARLY_FARE)
    for number, text in enumerate(bank.for_trade(trade), start=1):
        questions.append(Question(f"learned_{number}", "yesno", text, text))
    return questions
