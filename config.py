import os

class Config:
    SECRET_KEY = os.getenv('SECRET_KEY', 'v0KHRJkUOx8AMkribUWMeEspb50IyyLf')
    SQLALCHEMY_DATABASE_URI = os.getenv(
        'DATABASE_URL',
        'mysql+pymysql://root:123pwd@localhost:3306/code_audit?charset=utf8mb4'
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY', 'vH6KMdvK6mC1x3KMxbfbCteDVPHinB2ovDVhyBOpLchuGRjEVj6TM3fPyPq3i3cH')


    JWT_BLACKLIST_ENABLED = True
    JWT_BLACKLIST_TOKEN_CHECKS = ['access', 'refresh']

    DEEPSEEK_KEY = os.getenv('DEEPSEEK_KEY', 'sk-0a1051c50a064df48c7009859c009a54')
    OPENAI_KEY = os.getenv('OPENAI_KEY', '0')

