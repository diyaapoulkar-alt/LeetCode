class Solution {
    public int lengthOfLastWord(String s) {
        int i=s.length() - 1;
        int count=0;

        // skip the whitespaces
        while(i>=0 && s.charAt(i)==' '){
            i--;
        }
        //now to count the length of last word
        while(i>=0 && s.charAt(i)!=' '){
            count++;
            i--;
        }
        return count;
    }
}