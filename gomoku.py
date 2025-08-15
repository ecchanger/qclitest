class Gomoku:
    def __init__(self, size=15):
        self.size = size
        self.board = [[' ' for _ in range(size)] for _ in range(size)]
        self.current_player = 'X'
        self.game_over = False
        self.winner = None
    
    def display_board(self):
        print("   " + " ".join([f"{i:2}" for i in range(self.size)]))
        for i, row in enumerate(self.board):
            print(f"{i:2} " + " ".join([f" {cell}" for cell in row]))
        print()
    
    def is_valid_move(self, row, col):
        return (0 <= row < self.size and 
                0 <= col < self.size and 
                self.board[row][col] == ' ')
    
    def make_move(self, row, col):
        if not self.is_valid_move(row, col):
            return False
        
        self.board[row][col] = self.current_player
        
        if self.check_winner(row, col):
            self.game_over = True
            self.winner = self.current_player
        else:
            self.current_player = 'O' if self.current_player == 'X' else 'X'
        
        return True
    
    def check_winner(self, row, col):
        directions = [(0, 1), (1, 0), (1, 1), (1, -1)]
        
        for dr, dc in directions:
            count = 1
            
            for direction in [1, -1]:
                r, c = row + direction * dr, col + direction * dc
                while (0 <= r < self.size and 
                       0 <= c < self.size and 
                       self.board[r][c] == self.current_player):
                    count += 1
                    r += direction * dr
                    c += direction * dc
            
            if count >= 5:
                return True
        
        return False
    
    def is_board_full(self):
        return all(cell != ' ' for row in self.board for cell in row)
    
    def play(self):
        print("欢迎来到五子棋游戏！")
        print("玩家 X 先手，玩家 O 后手")
        print("输入格式：行 列 (例如: 7 7)")
        print("输入 'quit' 退出游戏\n")
        
        while not self.game_over:
            self.display_board()
            print(f"轮到玩家 {self.current_player}")
            
            try:
                user_input = input("请输入位置 (行 列): ").strip()
                
                if user_input.lower() == 'quit':
                    print("游戏结束！")
                    break
                
                row, col = map(int, user_input.split())
                
                if self.make_move(row, col):
                    if self.game_over:
                        self.display_board()
                        print(f"恭喜！玩家 {self.winner} 获胜！")
                        break
                    elif self.is_board_full():
                        self.display_board()
                        print("平局！棋盘已满。")
                        break
                else:
                    print("无效的移动！请重试。")
                    
            except (ValueError, IndexError):
                print("输入格式错误！请输入两个数字，用空格分隔。")
            except KeyboardInterrupt:
                print("\n游戏结束！")
                break


if __name__ == "__main__":
    game = Gomoku()
    game.play()