# -*- coding: utf-8 -*-
"""
Created on Wed Jan 15 05:30:00 2025

@author: shrav
"""
import math
import pandas as pd
import matplotlib.pyplot as plt
import random

"""
class : Player: to represent a player
"""
class Player:
    """
    Function : constructor for player object initialize with rating 1500
    """
    def __init__ (self):
        self.rating = 1500
        return
    
    """
    Function : set_rating : to change rating
    Arguments :
    is_win : if player has won or not
    probability : probability of player to win
    """
    def set_rating(self, is_win, probability):
        #set players rating according to formula
        if is_win:
            self.rating = self.rating + 5 * (1 - probability)
        else:
            self.rating = self.rating - 5 * (probability)
        return

"""
Function : probability : to calculate player's probability of winning
arguments :
player_1 : first player 
player_2 : second player
"""    
def probability(player_1, player_2):
    a = player_1.rating
    b = player_2.rating
    exp = math.e ** ((a - b) / 100)
    
    return (exp / (1 + exp))

#make player objects representing players
zero = Player()
one = Player()
two = Player()
three = Player()
four = Player()
five = Player()
six = Player()
seven = Player()
#list of players
player_list = [zero, one, two, three, four, five, six, seven]

"""
Function : calculate_ratings : to calculate ratings from past matches
arguments :
filename : name of file containing data about past matches
"""    
def calculate_ratings(filename):
    try:
        #open csv file to read
        df = pd.read_csv(filename, index_col = 0)
        for index, row in df.iterrows():
            #change ratings according to given formula
            if row['player_A'] == row['winner']:
                player_list[row['player_A']].set_rating(True, probability(player_list[row['player_A']], player_list[row['player_B']]))
                player_list[row['player_B']].set_rating(False, probability(player_list[row['player_B']], player_list[row['player_A']]))
            else:
                player_list[row['player_A']].set_rating(False, probability(player_list[row['player_A']], player_list[row['player_B']]))
                player_list[row['player_B']].set_rating(True, probability(player_list[row['player_B']], player_list[row['player_A']]))
    except FileNotFoundError:
        print("File ",filename," does not exist")
    except:
        print("Error while accessing data in ",filename)
    else:
        df.close()
    finally:
        return {'0' : zero.rating, '1' : one.rating, '2' : two.rating, 
               '3' : three.rating, '4' : four.rating, '5' : five.rating,
               '6' : six.rating, '7' : seven.rating}

"""
Function : display_ratings : display ratings in a bar graph
arguments : 
ratings_dict : dictionary containing ratings
"""
def display_ratings(ratings_dict):
    #display bar graph   
    plt.figure(figsize=(6,5))
    players = [x for x in range(8)]
    ratings = [ratings_dict[str(i)] for i in players]

    plt.ylabel('Rating', fontsize = 20)
    plt.xlabel('Player', fontsize = 20)
    plt.ylim(1200,1800)

    plt.xticks(fontsize = 15)
    plt.yticks([i*50 + 1200 for i in range(13)], fontsize = 10)
    plt.bar(players, ratings)

    plt.tight_layout()
    plt.savefig('projections.pdf')
    plt.show()
    
    return

"""
Function : match : to simulate a match
Arguments :
player_1 and player_2 : the two players in the match
Returns:
winner of the match
"""
def match(player_1, player_2):
    #return winner according to given formula
    if random.random() < (probability(player_1, player_2)):
        return player_1
    else:
        return player_2

"""
Function : project_win_probs : calculates probabilities of players to win]
Arguments :
ratings_dict : dictionary containing ratings

"""
def project_win_probs(ratings_dict):
    #counters to keep track of matches won
    zer_count = 0
    one_count = 0
    two_count = 0
    thr_count = 0
    fou_count = 0
    fiv_count = 0
    six_count = 0
    sev_count = 0
    win_count = {zero : zer_count, one : one_count, two : two_count,
                 three : thr_count, four : fou_count, five : fiv_count,
                 six : six_count, seven : sev_count}
    #simulate tournament 
    for n in range(100):
        winner = (match(match(match(zero, seven), match(one, six)), match(match(two, five), match(three, four))))
        win_count[winner] += 1
    #return dictionary with probabilities    
    return {'0' : zer_count/100, '1' : one_count/100, '2' : two_count/100,
            '3' : thr_count/100, '4' : fou_count/100, '5' : fiv_count/100,
            '6' : six_count/100, '7' : sev_count/100}

"""
Function : display_probs : displays probability in a pie chart
Arguments :
prob_dict : dictionary representing probabilities of players to win
"""
def display_probs(prob_dict):
    plt.figure(figsize = (6,5))
    y = [prob_dict[str(x)] for x in range(8)]
    plt.pie(y, labels = ['0', '1', '2', '3', '4', '5', '6', '7'])
    plt.savefig('projections_pie.pdf')
    plt.show()
    return
    
    

    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    