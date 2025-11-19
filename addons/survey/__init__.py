# Part of Odoo. See LICENSE file for full copyright and licensing details.
import random

from . import controllers
from . import models
from . import wizard


NICKNAMES = [
    'Karam', 'Lakely', 'Lavelle', 'Girard', 'Lucan', 'Mishal', 'Alessandro', 'Mikia', 'Teddy', 'Zuriel', 'Kaemon',
    'Sanjith', 'Nekita', 'Keondra', 'Arienna', 'Codi', 'Battal', 'Rashard', 'Secily', 'Izaak', 'Mark', 'Kaleen',
    'Divine', 'Kelechi', 'Meric', 'Majesty', 'Chantel', 'Edgar', 'Mariela', 'Alexavier', 'Jakera', 'Cocoa', 'Livi',
    'Jermane', 'Jubilee', 'Azariah', 'Khaleel', 'Benjamine', 'Rehana', 'Junita', 'Sumner', 'Chole', 'Chandler',
    'Refugio', 'Coralie', 'Brithany', 'Philomena', 'Ajayla', 'Tristen', 'Annsleigh'
]


def _post_init(env):
    survey = env.ref('survey.survey_demo_burger_quiz')
    nickname_question = env['survey.question'].create({
        'survey_id': survey.id,
        "sequence": 0,
        "title": 'What should we call you?',
        "question_type": 'char_box',
        "constr_mandatory": True,
        "save_as_nickname": True,
    })
    survey.invalidate_recordset()
    survey.action_start_session()
    env.cr.commit()  # Need different timestamps to include answers
    survey._session_open()
    # Pre-set for performance
    answers = [survey._create_answer(nickname=f'{nickname} #{idx}') for idx, nickname in enumerate(NICKNAMES)]
    assert not survey.session_question_id
    survey._session_switch_question()
    env.cr.commit()  # Need different timestamps to include answers
    assert survey.session_question_id == nickname_question
    env["survey.user_input.line"].create(
        [
            {
                "user_input_id": answer.id,
                "question_id": nickname_question.id,
                'answer_type': 'char_box',
                "value_char_box": nickname,
            }
            for nickname, answer in zip(NICKNAMES, answers)
        ]
    )
    survey._session_switch_question(0)
    subject = env.ref('survey.survey_demo_burger_quiz_p1_q1')
    assert survey.session_question_id == subject
    env.cr.commit()

    geography = env.ref('survey.survey_demo_burger_quiz_p1_q1_sug1')
    env['survey.user_input.line'].create([
        {
            'user_input_id': answer.id,
            'question_id': subject.id,
            'answer_type': 'suggestion',
            'suggested_answer_id': geography.id,
        } for answer in answers
    ])

    survey._session_switch_question(0)
    env.cr.commit()
    nile = env.ref('survey.survey_demo_burger_quiz_p2_q1')
    assert survey.session_question_id == nile
    nile_options = nile.suggested_answer_ids
    max(nile_options, key=lambda o: o.answer_score).answer_score *= .8  # make multiple counts without tweaking time
    random.seed(2)
    env['survey.user_input.line'].create([
        {
            'user_input_id': answer.id,
            'question_id': subject.id,
            'answer_type': 'suggestion',
            'suggested_answer_id': nile_options[random.randint(0, len(nile_options) - 1)].id,
        } for answer in answers
    ])

    survey._session_switch_question(0)
    env.cr.commit()
    city = env.ref('survey.survey_demo_burger_quiz_p2_q2')
    assert survey.session_question_id == city
    city_options = city.suggested_answer_ids
    env['survey.user_input.line'].create([
        {
            'user_input_id': answer.id,
            'question_id': city.id,
            'answer_type': 'suggestion',
            'suggested_answer_id': city_options[random.randint(0, len(city_options) - 1)].id,
        } for answer in answers
    ])
