import hashlib
target1 = '831c237928e6212bedaa4451a514ace3174562f6761f6a157a2fe5082b36e2fb'
target2 = 'ac9689e2272427085e35b9d3e3e8bed88cb3434828b43b86fc0596cad4c6e270'
candidates = ['1234', '0000', 'hong', 'admin', 'cinema', 'pass', '1111', 'test', 'hong123', 'hong1234', 'password', 'qwer1234', '123456', 'abc123']
for pw in candidates:
    h = hashlib.sha256(pw.encode()).hexdigest()
    if h == target1: print(f'user1(hong@cinema.com) pw={pw}')
    if h == target2: print(f'user2(admin@cinema.com) pw={pw}')
print('user3(green@naver.com) pw=1234 (confirmed)')
