from sqlalchemy import create_engine, Column, Integer, String, Boolean, DateTime, Text, ForeignKey, Float
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime, timedelta, timezone
import json
from config import DATABASE_PATH

Base = declarative_base()
engine = create_engine(f'sqlite:///{DATABASE_PATH}', echo=False)
SessionLocal = sessionmaker(bind=engine)

# --- ТАБЛИЦА ГРУПП ---
class Group(Base):
    __tablename__ = 'groups'
    id = Column(Integer, primary_key=True)
    group_id = Column(Integer, unique=True, nullable=False)
    group_name = Column(String, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    settings = Column(Text, default='{}')
    captcha_enabled = Column(Boolean, default=False)  # ← НОВОЕ ПОЛЕ
    
    banned_words = relationship("BannedWord", back_populates="group", cascade="all, delete-orphan")
    violations = relationship("Violation", back_populates="group", cascade="all, delete-orphan")

# --- ТАБЛИЦА ЗАПРЕЩЕННЫХ СЛОВ ---
class BannedWord(Base):
    __tablename__ = 'banned_words'
    id = Column(Integer, primary_key=True)
    group_id = Column(Integer, ForeignKey('groups.id'), nullable=False)
    word = Column(String, nullable=False)
    is_regex = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    group = relationship("Group", back_populates="banned_words")

# --- ТАБЛИЦА НАРУШЕНИЙ ---
class Violation(Base):
    __tablename__ = 'violations'
    id = Column(Integer, primary_key=True)
    group_id = Column(Integer, ForeignKey('groups.id'), nullable=False)
    user_id = Column(Integer, nullable=False)
    username = Column(String, nullable=True)
    message_text = Column(Text, nullable=True)
    banned_word = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    group = relationship("Group", back_populates="violations")

# --- ТАБЛИЦА ПОДПИСОК ---
class UserSubscription(Base):
    __tablename__ = 'user_subscriptions'
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, unique=True, nullable=False)
    plan = Column(String, nullable=False)  # basic, pro, business, trial
    active = Column(Boolean, default=True)
    start_date = Column(DateTime, default=datetime.utcnow)
    end_date = Column(DateTime, nullable=True)
    groups_limit = Column(Integer, default=3)
    words_limit = Column(Integer, default=100)
    auto_renew = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Поля для пробного периода
    trial_used = Column(Boolean, default=False)
    trial_started = Column(DateTime, nullable=True)
    trial_end = Column(DateTime, nullable=True)

# --- ТАБЛИЦА ПЛАТЕЖЕЙ ---
class Payment(Base):
    __tablename__ = 'payments'
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, nullable=False)
    payment_id = Column(String, unique=True, nullable=False)
    amount = Column(Float, nullable=False)
    currency = Column(String, nullable=False)
    plan = Column(String, nullable=False)
    status = Column(String, default='pending')
    payment_method = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

# --- ТАБЛИЦА РЕПОСТА ---
class RepostRule(Base):
    __tablename__ = 'repost_rules'
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, nullable=False)
    source_channel = Column(String, nullable=False)
    target_channel = Column(String, nullable=False)
    replace_rules = Column(Text, default='{}')
    is_active = Column(Boolean, default=True)
    last_post_id = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

Base.metadata.create_all(engine)

# ==================== ФУНКЦИИ ДЛЯ РАБОТЫ ====================

# --- ГРУППЫ ---
def get_or_create_group(group_id, group_name=None):
    session = SessionLocal()
    group = session.query(Group).filter_by(group_id=group_id).first()
    if not group:
        group = Group(group_id=group_id, group_name=group_name, captcha_enabled=False)
        session.add(group)
        session.commit()
    session.close()
    return group

def get_group_settings(group_id):
    session = SessionLocal()
    group = session.query(Group).filter_by(group_id=group_id).first()
    settings = {
        "delete_message": True,
        "warn_user": True,
        "ban_after_warns": 3,
        "notify_admins": False,
        "ignore_admins": True
    }
    if group and group.settings:
        try:
            saved = json.loads(group.settings)
            settings.update(saved)
        except:
            pass
    session.close()
    return settings

def update_group_settings(group_id, **kwargs):
    session = SessionLocal()
    group = session.query(Group).filter_by(group_id=group_id).first()
    if group:
        settings = json.loads(group.settings) if group.settings else {}
        settings.update(kwargs)
        group.settings = json.dumps(settings)
        session.commit()
    session.close()

# --- ЗАПРЕЩЕННЫЕ СЛОВА ---
def add_banned_word(group_id, word, is_regex=False):
    session = SessionLocal()
    group = session.query(Group).filter_by(group_id=group_id).first()
    if group:
        existing = session.query(BannedWord).filter_by(group_id=group.id, word=word).first()
        if not existing:
            banned_word = BannedWord(group_id=group.id, word=word, is_regex=is_regex)
            session.add(banned_word)
            session.commit()
            session.close()
            return True
    session.close()
    return False

def remove_banned_word(group_id, word):
    session = SessionLocal()
    group = session.query(Group).filter_by(group_id=group_id).first()
    if group:
        banned_word = session.query(BannedWord).filter_by(group_id=group.id, word=word).first()
        if banned_word:
            session.delete(banned_word)
            session.commit()
            session.close()
            return True
    session.close()
    return False

def get_banned_words(group_id):
    session = SessionLocal()
    group = session.query(Group).filter_by(group_id=group_id).first()
    words = []
    if group:
        words = [bw.word for bw in group.banned_words]
    session.close()
    return words

# --- НАРУШЕНИЯ ---
def log_violation(group_id, user_id, username, message_text, banned_word):
    session = SessionLocal()
    group = session.query(Group).filter_by(group_id=group_id).first()
    if group:
        violation = Violation(
            group_id=group.id,
            user_id=user_id,
            username=username,
            message_text=message_text,
            banned_word=banned_word
        )
        session.add(violation)
        session.commit()
    session.close()

def get_violations_count(group_id, user_id=None):
    session = SessionLocal()
    group = session.query(Group).filter_by(group_id=group_id).first()
    count = 0
    if group:
        query = session.query(Violation).filter_by(group_id=group.id)
        if user_id:
            query = query.filter_by(user_id=user_id)
        count = query.count()
    session.close()
    return count

# ==================== ПОДПИСКИ ====================

def get_user_subscription(user_id):
    session = SessionLocal()
    sub = session.query(UserSubscription).filter_by(user_id=user_id).first()
    session.close()
    return sub

def create_or_update_subscription(user_id, plan, groups_limit, words_limit, duration_days=30):
    session = SessionLocal()
    sub = session.query(UserSubscription).filter_by(user_id=user_id).first()
    
    end_date = datetime.now(timezone.utc) + timedelta(days=duration_days)
    
    if sub:
        sub.plan = plan
        sub.active = True
        sub.groups_limit = groups_limit
        sub.words_limit = words_limit
        sub.end_date = end_date
        sub.updated_at = datetime.now(timezone.utc)
        # Сбрасываем пробный период
        sub.trial_used = False
        sub.trial_started = None
        sub.trial_end = None
    else:
        sub = UserSubscription(
            user_id=user_id,
            plan=plan,
            active=True,
            groups_limit=groups_limit,
            words_limit=words_limit,
            end_date=end_date
        )
        session.add(sub)
    
    session.commit()
    session.close()
    return sub

def check_subscription_valid(user_id):
    sub = get_user_subscription(user_id)
    if not sub or not sub.active:
        return False
    if sub.end_date and datetime.now(timezone.utc) > sub.end_date:
        sub.active = False
        session = SessionLocal()
        session.commit()
        session.close()
        return False
    return True

# ==================== ПРОБНЫЙ ПЕРИОД ====================

def activate_trial(user_id, days=3):
    session = SessionLocal()
    sub = session.query(UserSubscription).filter_by(user_id=user_id).first()
    
    now = datetime.now(timezone.utc)
    trial_end = now + timedelta(days=days)
    
    if sub:
        sub.plan = "trial"
        sub.active = True
        sub.trial_used = True
        sub.trial_started = now
        sub.trial_end = trial_end
        sub.groups_limit = 3
        sub.words_limit = 50
        sub.start_date = now
        sub.end_date = trial_end
        sub.updated_at = now
    else:
        sub = UserSubscription(
            user_id=user_id,
            plan="trial",
            active=True,
            trial_used=True,
            trial_started=now,
            trial_end=trial_end,
            groups_limit=3,
            words_limit=50,
            start_date=now,
            end_date=trial_end
        )
        session.add(sub)
    
    session.commit()
    session.close()
    return sub

def has_active_trial(user_id):
    session = SessionLocal()
    sub = session.query(UserSubscription).filter_by(user_id=user_id).first()
    session.close()
    
    if not sub or not sub.active:
        return False
    
    if sub.plan != "trial":
        return False
    
    if sub.trial_end and datetime.now(timezone.utc) > sub.trial_end:
        return False
    
    return True

def get_trial_days_left(user_id):
    session = SessionLocal()
    sub = session.query(UserSubscription).filter_by(user_id=user_id).first()
    session.close()
    
    if not sub or not sub.trial_end:
        return 0
    
    delta = sub.trial_end - datetime.now(timezone.utc)
    return max(0, delta.days)

def has_used_trial(user_id):
    session = SessionLocal()
    sub = session.query(UserSubscription).filter_by(user_id=user_id).first()
    session.close()
    return sub and sub.trial_used

# ==================== ПЛАТЕЖИ ====================

def log_payment(user_id, payment_id, amount, currency, plan, method, status='pending'):
    session = SessionLocal()
    payment = Payment(
        user_id=user_id,
        payment_id=payment_id,
        amount=amount,
        currency=currency,
        plan=plan,
        payment_method=method,
        status=status
    )
    session.add(payment)
    session.commit()
    session.close()
    return payment

def update_payment_status(payment_id, status):
    session = SessionLocal()
    payment = session.query(Payment).filter_by(payment_id=payment_id).first()
    if payment:
        payment.status = status
        session.commit()
    session.close()

# ==================== КАПЧА ====================

def toggle_captcha(group_id):
    """Включить/выключить капчу в группе"""
    session = SessionLocal()
    group = session.query(Group).filter_by(group_id=group_id).first()
    if group:
        group.captcha_enabled = not group.captcha_enabled
        session.commit()
        session.close()
        return group.captcha_enabled
    session.close()
    return False

def is_captcha_enabled(group_id):
    """Проверить, включена ли капча в группе"""
    session = SessionLocal()
    group = session.query(Group).filter_by(group_id=group_id).first()
    if group:
        result = group.captcha_enabled
        session.close()
        return result
    session.close()
    return False

# ==================== РЕПОСТ ====================

def get_repost_rules(user_id):
    session = SessionLocal()
    rules = session.query(RepostRule).filter_by(user_id=user_id).all()
    session.close()
    return rules

def delete_repost_rule(rule_id):
    session = SessionLocal()
    rule = session.query(RepostRule).filter_by(id=rule_id).first()
    if rule:
        session.delete(rule)
        session.commit()
    session.close()