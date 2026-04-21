#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <ctype.h>
#include <math.h>

typedef struct node {
    int value;
    struct node *next;
} node;

// push on stack
node* push(node *top, int val) {
    node *new_node = malloc(sizeof(node));
    if (!new_node) {
        perror("malloc failed");
        exit(1);
    }
    //sets to top and the current top to next
    new_node->value = val;
    new_node->next = top;
    return new_node;
}

// pop on stack
node* pop(node *top, int *val) {
    if (!top) return NULL;
    //free only after you are able to retrieve the original top back.
    node *temp = top;
    *val = top->value;
    top = top->next;
    free(temp);
    return top;
}

// prints the stack assuming top on left
void pstack(node *top, int first) {
    if (!top) {
        if (first)
            puts("[ ]");
        return;
    }
    if (first)
        printf("[ ");
    printf("%d", top->value);
    if (top->next) {
        printf(", ");
        pstack(top->next, 0);
    } else {
        puts(" ]");
    }
}

// clear stack. similar to linkedlist clearing.
void free_stack(node *top) {
    while (top) {
        node *temp = top;
        top = top->next;
        free(temp);
    }
}

int main() {
    node *stack = NULL;
    char buffer[4096];

    while (fgets(buffer, sizeof(buffer), stdin)) {

        char *token = strtok(buffer, " \t\n");

        while (token) {

            // try to read number or token (hence the + - *, that it reads in)
            char *endptr;
            long val = strtol(token, &endptr, 10);

            if (*endptr == '\0') {
                // number is pushed
                stack = push(stack, (int)val);
            }
            else if (strcmp(token, "+") == 0 ||
                     strcmp(token, "-") == 0 ||
                     strcmp(token, "*") == 0 ||
                     strcmp(token, "p") == 0) {

                int a, b;

                // simply if not enough values
                if (!stack || !stack->next) {
                    pstack(stack, 1);
                    free_stack(stack);
                    return 0;
                }

                // pop two values
                stack = pop(stack, &b);
                stack = pop(stack, &a);

                int result;

                // where the operation happens. takes in the arg and returns it in the result
                if (strcmp(token, "+") == 0)
                    result = a + b;
                else if (strcmp(token, "-") == 0)
                    result = a - b;
                else if (strcmp(token, "*") == 0)
                    result = a * b;
                else
                    result = (int)pow(a, b);

                // push that result you retrieved
                stack = push(stack, result);
            }
            else {
                
                pstack(stack, 1);
                free_stack(stack);
                return 0;
            }

            token = strtok(NULL, " \t\n");
        }
    }

    // free and return
    pstack(stack, 1);
    free_stack(stack);
    return 0;
}
