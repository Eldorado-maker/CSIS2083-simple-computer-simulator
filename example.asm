# CSIS2083 example: add two values, store result, compare and output
LOAD R1, 10
LOAD R2, 20
ADD R3, R1, R2
STORE 5, R3
OUTPUT R3
CMP R3, 30
JZ 8
LOAD R0, 999
HALT
