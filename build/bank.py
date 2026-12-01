#!/usr/bin/env python3
# A bank (server) in Python - CSCI 368
# Adapted from Ivan Velichko's TCP Sockets Tutorial
# Any/all of this code can be 

import sys
import socket
import argparse #check if we can import but i dont see why not 
from os import _exit as quit,urandom
from cryptography.fernet import Fernet, InvalidToken

def valid_port(port):
	if port.isdigit() == False: 
		return False 
	if port[0] == '0':
		return False
	if int(port) < 1024 or int(port) > 65535:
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
def cents_string(cents):
	dollars = cents // 100 
	remaining = cents % 100 
	return str(dollars) + "." + str(remaining).zfill(2)
	
def valid_account(account):
	if len(account) < 1 or len(account)>122:
		return False
		# Characters are restricted to lowercase letters, hyphens, dots, underscores, and digits.	
	for char in account:
		if not (char.islower() or char.isdigit() or char in "-_."):
			return False
	return True



def main():
    # TODO: parse arguments (see example in atm.py)
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("-s", default="bank.auth", help="authentification file") #authentification file
    parser.add_argument("-p", default="3000", help="port") #port
    args = parser.parse_args()
    if not valid_port(args.p):
    	sys.exit(255)
    if not valid_filename(args.s):
    	sys.exit(255)
  	

    # Set up socket
    serv_sock = socket.socket(
        socket.AF_INET,      # IPv4 Internet socket
        socket.SOCK_STREAM,  # stream-oriented socket
        proto=0              # choose the default protocol: TCP for AF_INET + SOCK_STREAM
    )

    # Bind to socket and start listening
    # TODO: replace the hardcoded port with command line arguments
    serv_sock.bind(('0.0.0.0', int(args.p)))
    serv_sock.listen(10) # argument determines max number of queued connections
    
    try:
    	with open(args.s,"rb") as auth_file:
    		secret = auth_file.read()
    	cipher = Fernet(secret)
    except FileNotFoundError:
    	try:
    		with open(args.s, "xb") as auth_file:
    			secret= Fernet.generate_key()
    			auth_file.write(secret)
    		cipher = Fernet(secret)
    		print("created",flush=True)
    	except FileExistsError:
    		sys.exit(255)
    except ValueError:
    	sys.exit(255)


    # Main loop: accept a connection, receive, send
    accounts = {} #dictionary for accounts and their balances and card
    while True:
        # accept a new connection from the backlog queue
        client_sock, client_addr = serv_sock.accept()
        client_sock.settimeout(10) #bank won't wait forever 
        
        # message loop
        # TODO: do something more interesting than echo data back!
        try:
        	chunks = []
        	while(True): #Note: Python's send and recv methods expect bytes! check out encode + decode methods
        		data = client_sock.recv(2048)
        		if not data:
        			break
        		chunks.append(data)

        	#client_sock.sendall(b''.join(chunks))
        	try:
        		message = cipher.decrypt(b''.join(chunks)).decode()
        	except(InvalidToken,UnicodeDecodeError):
        		print("protocol_error", flush=True)
        		client_sock.sendall(cipher.encrypt(b"protocol_error"))
        		continue
        		
        	parts = message.split()
        	if len(parts) == 0:
        		print("protocol_error", flush=True)
        		client_sock.sendall(cipher.encrypt(b"protocol_error"))
        		continue
        	if len(parts) >=2 and parts[0] in ("New", "Get","Deposit","Withdraw"):
        		if not valid_account(parts[1]):
        			print("protocol_error", flush=True)
        			client_sock.sendall(cipher.encrypt(b"protocol_error"))
        			continue
        	
        	try:
        		if len(parts) == 4 and parts[0] == "New": #new account 
        			balance = int(parts[2])
        			account = parts[1]
        			card = parts[3]
        			if balance < 1000 or balance > 429496729599:
        				print("protocol_error", flush=True)
        				client_sock.sendall(cipher.encrypt(b"protocol_error"))
        				continue
        			if account not in accounts:
        				accounts[account] = [balance,card]
        				print('{"account":"' + account + '","initial_balance":' + cents_string(balance) + '}',flush=True)
        				client_sock.sendall(cipher.encrypt(b"success"))
        			else:
        				client_sock.sendall(cipher.encrypt(b"fail"))
        		elif len(parts) == 3 and parts[0] == "Get":
        			account = parts[1]
        			card = parts[2]
        			if account in accounts:
        				if accounts[account][1] == card:
        					balance=accounts[account][0]
        					print('{"account":"' + account + '","balance":' + cents_string(balance) + '}',flush=True)
        					client_sock.sendall(cipher.encrypt(str(balance).encode()))
        				else:
        					client_sock.sendall(cipher.encrypt(b"fail"))
        			else:
        				client_sock.sendall(cipher.encrypt(b"fail"))
        				
        		elif len(parts) == 4 and parts[0] == "Deposit": #deposit 
        			deposit = int(parts[2])
        			account = parts[1]
        			card = parts[3]
        			if deposit <= 0 or deposit > 429496729599:
        				print("protocol_error", flush=True)
        				client_sock.sendall(cipher.encrypt(b"protocol_error"))
        				continue
        			if account in accounts:
        				if accounts[account][1] == card:
        					accounts[account][0] += deposit
        					print('{"account":"' + account + '","deposit":' + cents_string(deposit) + '}',flush=True)
        					client_sock.sendall(cipher.encrypt(b"success"))
        				else:
        					client_sock.sendall(cipher.encrypt(b"fail"))
        			else:
        				client_sock.sendall(cipher.encrypt(b"fail"))
        		elif len(parts) == 4 and parts[0] == "Withdraw":
        			withdraw = int(parts[2])
        			account = parts[1]
        			card = parts[3]
        			if withdraw <= 0 or withdraw > 429496729599:
        				print("protocol_error", flush=True)
        				client_sock.sendall(cipher.encrypt(b"protocol_error"))
        				continue
        			if account in accounts:
        				if accounts[account][1] == card:
        					if accounts[account][0] >= withdraw:
        						accounts[account][0] -= withdraw
        						print('{"account":"' + account + '","withdraw":' + cents_string(withdraw) + '}',flush=True)
        						client_sock.sendall(cipher.encrypt(b"success"))
        					else:
        						client_sock.sendall(cipher.encrypt(b"insufficient"))
        				else:
        					client_sock.sendall(cipher.encrypt(b"fail"))
        			else:
        				client_sock.sendall(cipher.encrypt(b"fail"))
        		else:
        			client_sock.sendall(cipher.encrypt(b"protocol_error"))
        	except ValueError:
        		print("protocol_error", flush=True)
        		client_sock.sendall(cipher.encrypt(b"protocol_error"))
        		continue
        except(socket.timeout,OSError):
        	print("protocol_error",flush=True)
        finally:
        		client_sock.close()
        	
        	
        	

if __name__ == "__main__":
    main()
