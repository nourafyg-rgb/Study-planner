import streamlit as st
import pandas as pd
import calendar
import random
from datetime import timedelta, date

# --- 1. Page Settings ---
st.set_page_config(page_title="Smart Study Planner Pro", layout="wide")
st.title("📅 Smart Study Planner Pro")

# --- 2. Initialize Memory ---
if "tasks" not in st.session_state:
    st.session_state.tasks = []
if "completed_tasks" not in st.session_state:
    st.session_state.completed_tasks = set()
if "xp" not in st.session_state:
    st.session_state.xp = 0
if "streak" not in st.session_state:
    st.session_state.streak = 0
if "last_study_date" not in st.session_state:
    st.session_state.last_study_date = None
if "badges" not in st.session_state:
    st.session_state.badges = []

# --- 3. AI Motivation ---
def get_ai_motivation(subject):
    quotes = [
        f"Success in {subject} is the sum of small efforts repeated daily!",
        f"Your future self will thank you for studying {subject} today.",
        f"Don't stop until you're proud of your progress in {subject}.",
        f"Expertise in {subject} is built one chapter at a time. Keep going!"
    ]
    return random.choice(quotes)

# --- 4. GAMIFICATION HELPERS ---

def award_xp(chapters):
    xp_earned = chapters * 10
    st.session_state.xp += xp_earned
    return xp_earned

def update_streak():
    today = date.today()
    last = st.session_state.last_study_date

    if last is None:
        st.session_state.streak = 1
    elif (today - last).days == 1:
        st.session_state.streak += 1
    elif (today - last).days > 1:
        st.session_state.streak = 1  
    st.session_state.last_study_date = today

def check_badges():
    badges = st.session_state.badges
    xp = st.session_state.xp
    streak = st.session_state.streak

    if xp >= 50 and "First Steps" not in badges:
        badges.append("First Steps")
        st.toast("Badge Unlocked: First Steps (50 XP)!", icon="🏅")
    if xp >= 200 and "Century Scholar" not in badges:
        badges.append("Century Scholar")
        st.toast("Badge Unlocked: Century Scholar (200 XP)!", icon="🎓")
    if xp >= 500 and "Knowledge Knight" not in badges:
        badges.append("Knowledge Knight")
        st.toast("Badge Unlocked: Knowledge Knight (500 XP)!", icon="⚔️")
    if streak >= 3 and "Hat Trick" not in badges:
        badges.append("Hat Trick")
        st.toast("Badge Unlocked: Hat Trick (3-day streak)!", icon="🔥")
    if streak >= 7 and "Week Warrior" not in badges:
        badges.append("Week Warrior")
        st.toast("Badge Unlocked: Week Warrior (7-day streak)!", icon="🗡️")
    st.session_state.badges = badges

# --- 5. PREDICTIVE MODEL ---

def predict_readiness(tasks_df, completed_set):
    if tasks_df.empty:
        return 0.0
    total_tasks = len(tasks_df)
    completed_count = len(completed_set)
    completion_rate = completed_count / total_tasks if total_tasks > 0 else 0.0
    streak_factor = min(st.session_state.streak, 7) / 7
    score = (0.6 * completion_rate + 0.4 * streak_factor) * 100
    return round(score, 1)

def get_readiness_label(score):
    if score >= 80: return "Exam Ready!", "green"
    elif score >= 50: return "On Track", "orange"
    else: return "Needs Work", "red"

# --- 6. Sidebar (Data Entry Only) ---
with st.sidebar:
    st.header("⚙️ Plan a New Subject")
    
    with st.form("study_form"):
        subject_input = st.text_input("Enter subject/event:")
        chapters = st.number_input("Amount of chapters:", min_value=1, step=1)
        study_days = st.number_input("Study days:", min_value=1, step=1)
        start_date = st.date_input("Start date:")
        days_of_week = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
        excluded_days = st.multiselect("Exclude days:", days_of_week)
        breaks = st.checkbox("Add breaks (1 off after 2 study days)")
        submitted = st.form_submit_button("Generate Schedule")

        if submitted:
            if not subject_input:
                st.error("Please enter a subject!")
            elif len(excluded_days) == 7:
                st.error("You can't exclude every day!")
            else:
                base_chapters = chapters // study_days
                extra_chapters = chapters % study_days
                current_date, scheduled, consecutive = start_date, 0, 0

                while scheduled < study_days:
                    if current_date.strftime("%A") in excluded_days:
                        current_date += timedelta(days=1)
                        continue
                    if breaks and consecutive == 2:
                        consecutive = 0
                        current_date += timedelta(days=1)
                        continue

                    scheduled += 1
                    consecutive += 1
                    chaps_today = base_chapters + (1 if scheduled <= extra_chapters else 0)

                    st.session_state.tasks.append({
                        "id": f"{subject_input}-{current_date}-{scheduled}",
                        "Date": current_date,
                        "Subject": subject_input,
                        "Chapters": int(chaps_today)
                    })
                    current_date += timedelta(days=1)
                st.success(f"Schedule for '{subject_input}' generated!")

    st.divider()
    st.header("🏆 Your Stats")
    st.metric(label="Total XP", value=f"{st.session_state.xp} XP")
    st.metric(label="Current Streak", value=f"{st.session_state.streak} day(s)")

    if st.session_state.badges:
        st.write("**Badges:**")
        for badge in st.session_state.badges:
            st.success(f"{badge}")

# --- 7. Main Content ---

# AI Motivation Section (Moved to Main)
st.header("✨ Daily Inspiration")
mot_col1, mot_col2 = st.columns([2, 1])
with mot_col1:
    mot_subject = st.selectbox("Pick a subject for motivation:", 
                               options=list(set(t['Subject'] for t in st.session_state.tasks)) if st.session_state.tasks else ["General"])
with mot_col2:
    st.write("##") # Alignment
    if st.button("Get Motivated!", use_container_width=True):
        st.toast(get_ai_motivation(mot_subject))
        st.info(get_ai_motivation(mot_subject))

st.divider()

if not st.session_state.tasks:
    st.info("Use the sidebar to generate your first study plan!")
else:
    df = pd.DataFrame(st.session_state.tasks)
    df['Date'] = pd.to_datetime(df['Date']).dt.date
    df['MonthYear'] = pd.to_datetime(df['Date']).dt.to_period('M')

    # Readiness Dashboard
    st.header("📈 Readiness Dashboard")
    score = predict_readiness(df, st.session_state.completed_tasks)
    label, color = get_readiness_label(score)

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Tasks Completed", f"{len(st.session_state.completed_tasks)} / {len(df)}")
    with col2:
        st.metric("Readiness Score", f"{score}%", delta=label)
    with col3:
        st.metric("Rank", "Novice" if score < 50 else "Scholar" if score < 80 else "Expert")

    st.progress(int(score))
    st.divider()

    # Calendar View
    st.header("🗓️ Monthly Schedule")
    calendar.setfirstweekday(calendar.SUNDAY)

    for month_period in sorted(df['MonthYear'].unique()):
        st.subheader(f"{month_period.strftime('%B %Y')}")
        cal = calendar.monthcalendar(month_period.year, month_period.month)
        day_names = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]

        h_cols = st.columns(7)
        for i, name in enumerate(day_names):
            h_cols[i].write(f"**{name}**")

        for week in cal:
            cols = st.columns(7)
            for i, day in enumerate(week):
                if day != 0:
                    with cols[i].container(border=True):
                        st.write(f"**{day}**")
                        cur_date = pd.Timestamp(month_period.year, month_period.month, day).date()
                        day_tasks = df[df['Date'] == cur_date]

                        for _, task in day_tasks.iterrows():
                            task_id = task['id']
                            was_done = task_id in st.session_state.completed_tasks
                            
                            is_done = st.checkbox("Done", key=task_id, value=was_done)

                            if is_done and not was_done:
                                st.session_state.completed_tasks.add(task_id)
                                award_xp(int(task['Chapters']))
                                update_streak()
                                check_badges()
                                st.rerun()
                            elif not is_done and was_done:
                                st.session_state.completed_tasks.discard(task_id)
                                st.session_state.xp = max(0, st.session_state.xp - int(task['Chapters']) * 10)
                                st.rerun()

                            if is_done:
                                st.caption(f"✅ {task['Subject']}")
                            else:
                                st.caption(f"📖 {task['Subject']} ({int(task['Chapters'])} chs)")
                else:
                    cols[i].write("")

    st.divider()
    with st.expander("📋 View Master Task List"):
        st.table(df.drop(columns=['MonthYear', 'id']))