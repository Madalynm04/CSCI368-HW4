#!/usr/bin/env python3
# An ATM (client) in Python - CSCI 368
#
#

import sys
import argparse     # https://docs.python.org/3/library/argparse.html
import socket       # https://docs.python.org/3/library/socket.html
from os import _exit as quit,urandom
from cryptography.fernet import Fernet, InvalidToken



#need to validate the amount specified for arguments 	
def valid_amount(amount): 
 		currency_split = amount.split(".") #split amount by its decimal
 		if len(currency_split) !=2: 
 			if len(currency_split) == 1:    #user could input 100 and forget the decimal we just add it here
 				amount = amount + '.00'
 				currency_split = amount.split(".")   
 			else:
 				return False 
 			
 		dollar = currency_split[0]
 		cent = currency_split[1]
 		
 		#At least one split is not a 0 
 		if dollar.isdigit() == False or cent.isdigit() == False: 
 			return False
 			
 		#cents must only have two decimal places 
 		if len(cent) > 2: 
 			return False
 		
 		#dollars can't have leading 0's 
 		if len(dollar) > 1 and dollar[0] == '0':
 			return False	
 				
 		#convert to int's and sum the final amount
 		final_amount = int(dollar)*100 + int(cent.ljust(2,"0"))
 		if final_amount > 429496729599:
 			return False 
 		#print(final_amount)
 		return final_amount
 
def valid_account(account):
	if len(account) < 1 or len(account)>122:
		return False
		# Characters are restricted to lowercase letters, hyphens, dots, underscores, and digits.	
	for char in account:
		if not (char.islower() or char.isdigit() or char in "-_."):
			return False
	return True
	
def valid_filename(file_name): 
	if len(file_name) < 1 or len(file_name) > 127:
		return False
	if len(file_name) == 1: #name '.' isn't allowed 
		if file_name[0] == '.':
			return False 
	if len(file_name) == 2: #name '..' isn't allowed
		if file_name[0] == '.' and file_name[1] == '.': 
			return False
	for char in file_name:
		if not(char.islower() or char.isdigit() or char in "-_."):
			return False 
	return True 
	
def valid_ip(ip_number): #valid IP under IPv4 32-bit addresses 
	ip = ip_number.split('.')
	if len(ip) != 4: 
		return False 
	for num in ip: 
		if num.isdigit() == False:
			return False 
		if int(num) < 0 or int(num) > 255: 
			return False 
	return True

def valid_port(port):
	if port.isdigit() == False: 
		return False 
	if port[0] == '0':
		return False
	if int(port) < 1024 or int(port) > 65535:
		return False 
	return True 
	
def cents_string(cents):
	dollars = cents // 100 
	remaining = cents % 100 
	return str(dollars) + "." + str(remaining).zfill(2)



def main():
    # Parse arguments
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("-a", help="account name (required)", required=True)
    #parser.add_argument("-p", help="port number", type=int)
    
    parser.add_argument("-s", default="bank.auth", help="authentification file") #authentification file 
    parser.add_argument("-i", default="127.0.0.1", help="IP address")  #IP address 
    parser.add_argument("-p", default="3000", help="port") #port 
    parser.add_argument("-c", help="card file") #card on file 
    
    # TODO: add more arguments (check out the argparse docs)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("-n", help="new account balance") #create a new account
    modes.add_argument("-d", help="deposit amount")
    modes.add_argument("-w", help="withdraw amount")
    modes.add_argument("-g",help="balance of account", action="store_true")
   		
 
    args=parser.parse_args()
    #print("arguments parsed")
    #checking card filename
    if args.c is None:
    	args.c = args.a + ".card"
    if not valid_filename(args.c):
    	sys.exit(255) 
    if args.n is not None:
    	try:
    		with open(args.c, "rb"):
    			sys.exit(255)
    	except FileNotFoundError:
    		pass
    else:
    	try:
    		with open(args.c, "rb") as card_file:
    			card = card_file.read().decode()
    	except FileNotFoundError:
    		sys.exit(255)
    #print("card checked ")
    #checking valid amount requested 
    if args.n != None: 
    	amount = valid_amount(args.n)
    	if amount is False or amount < 1000: 
    		sys.exit(255)
    #print("n amount checked")
    elif args.d != None: 
    	amount = valid_amount(args.d)
    	if amount is False or amount <= 0:
    		sys.exit(255)
    #print("d amount checked")
    elif args.w != None: 
    	amount = valid_amount(args.w)
    	if amount is False or amount<= 0:
    		sys.exit(255)
    else: 
    	amount = None
    #print("w amount checked")
  
    if amount == False: 
    	sys.exit(255)
    	
    	
    
    #checking account
    if not valid_account(args.a):
    	sys.exit(255)
    #checking filename 
    if not valid_filename(args.s):
    	sys.exit(255)
    #checking IP 
    if not valid_ip(args.i):
    	sys.exit(255)
    #checking port 
    if not valid_port(args.p):
    	sys.exit(255)
        	
    #print(amount)
    #print(valid_account("a" * 122))
    #print(valid_filename("abma_jsfbiurw"))
    #print(valid_ip("0.0.0.0"))
    
    # Create a client TCP socket
    # AF_INET = (host,port) where port is a pair 
    try:
    	with open(args.s, "rb") as auth_file:
    		secret = auth_file.read()
    	cipher = Fernet(secret)
    	#print("authentication key loaded")
    except (FileNotFoundError, ValueError):
    	sys.exit(255)
    
    
    
    client_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    client_sock.settimeout(10) #10 second timeout

    # Connect to the server
    # TODO: replace the hardcoded IP and port with command line arguments
    try:
    	client_sock.connect((args.i,int(args.p)))
    except(ConnectionRefusedError, socket.timeout,OSError):
    	sys.exit(63)

    # Send/receive some data
    # TODO: do something more interesting than send 'Hello world!'!
    # Note that Python's send and recv methods expect bytes! check out encode + decode methods
    #client_sock.sendall(b'Hello world!')
    if args.n is not None:
    	card = urandom(32).hex() #random card number 
    	message= "New " + args.a + " " + str(amount)+ " " + card
    	client_sock.sendall(cipher.encrypt(message.encode()))
    elif args.g:
    	message = "Get " + args.a + " " + card
    	client_sock.sendall(cipher.encrypt(message.encode()))
    elif args.d is not None:
    	message = "Deposit " + args.a + " " + str(amount) + " " + card
    	client_sock.sendall(cipher.encrypt(message.encode()))
    elif args.w is not None:
    	message = "Withdraw " + args.a + " " + str(amount) + " " + card
    	client_sock.sendall(cipher.encrypt(message.encode()))

    client_sock.shutdown(socket.SHUT_WR)
    

    #chunks = []
    try:
    	response = cipher.decrypt(client_sock.recv(2048)).decode()
    except (InvalidToken, UnicodeDecodeError):
    	sys.exit(63)
    if args.n is not None:
    	if response == "success":
    		print('{"account":"' + args.a + '","initial_balance":' + cents_string(amount) + '}',flush=True)
    		with open(args.c, "x") as card_file:
    			card_file.write(card)
    	if response == "fail":
    		#print("account already exists")
    		sys.exit(255)
    	else:
    		sys.exit(63)
    elif args.g:
    	if response == "fail":
    		#print("account does not exist")
    		sys.exit(255)
    	else:
    		try:
    			balance = int(response)
    			if balance < 0:
    				sys.exit(63)
    			#print("Balance: $",balance)
    			print('{"account":"' + args.a + '","balance":' + cents_string(balance) + '}',flush=True)
    		except ValueError:
    			sys.exit(63)
    elif args.d is not None:
    	if response == "success":
    		print('{"account":"' + args.a + '","deposit":' + cents_string(amount) + '}',flush=True)
    	elif response == "fail":
    		#print("account does not exist")
    		sys.exit(255)
    	else:
    		sys.exit(63)
    elif args.w is not None:
    	if response == "success":
    		print('{"account":"' + args.a + '","withdraw":' + cents_string(amount) + '}',flush=True)
    	elif response == "insufficient":
    		#print("insufficient funds, withdraw failed")
    		sys.exit(255)
    	elif response == "fail":
    		#print("withdraw failed")
    		sys.exit(255)
    	else:
    		sys.exit(63)
    else:
    	sys.exit(63)
       # data = client_sock.recv(2048)
        #if not data:
           # break
        #chunks.append(data)
    #print('Received', repr(b''.join(chunks)))
    	
   
    

    # Disconnect from the server:
    client_sock.close()


 
 		


if __name__ == "__main__":
    main()
    
    
